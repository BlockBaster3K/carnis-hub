package com.carnis.mod.world.infection;

import com.carnis.mod.block.FleshVeinsBlock;
import com.carnis.mod.block.HiveBody;
import com.carnis.mod.block.entity.FleshVeinsBlockEntity;
import com.carnis.mod.init.ModSounds;
import com.carnis.mod.network.ModMessages;
import com.carnis.mod.world.CarnisWorldData;
import com.carnis.mod.world.HiveNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.MultifaceBlock;
import net.minecraft.world.level.block.state.BlockState;

import javax.annotation.Nullable;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;

/** Bounded pulses along recorded parent links; legacy veins keep their existing tiers. */
public final class VeinTierEngine {
    private static final int MAX_CASCADE = 24; // Existing-world cut/lineage traversal.
    private static final int MAX_CHAIN = 8;    // Bounded lineage remains below MAX_CASCADE.
    private static final int MAX_CHILDREN = 2;
    private static final long BIOMASS_PER_HOST = 5L;
    private record Link(BlockPos pos, UUID identity) { }
    private record Node(ServerLevel level, BlockPos pos) { }
    // Scoped to the current synchronous host-conversion call, never persisted.
    private static final Set<Node> ABSORBING = new HashSet<>();
    private VeinTierEngine() { }

    @Nullable private static FleshVeinsBlockEntity entity(ServerLevel level, BlockPos pos) {
        return VeinMutationEngine.loaded(level, pos)
                && level.getBlockEntity(pos) instanceof FleshVeinsBlockEntity vein ? vein : null;
    }
    @Nullable private static Link parent(FleshVeinsBlockEntity vein) {
        BlockPos p = vein.parentPos(); UUID id = vein.parentIdentity();
        if (p == null || id == null) return null;
        BlockPos here = vein.getBlockPos();
        // The growth engine's host is adjacent and its new vein is adjacent to that host.
        if (Math.abs(p.getX() - here.getX()) > 2 || Math.abs(p.getY() - here.getY()) > 2
                || Math.abs(p.getZ() - here.getZ()) > 2 || p.equals(here)) return null;
        return new Link(p, id);
    }
    @Nullable private static FleshVeinsBlockEntity resolve(ServerLevel level, Link link) {
        FleshVeinsBlockEntity vein = entity(level, link.pos());
        return vein != null && link.identity().equals(vein.identity()) ? vein : null;
    }

    /** Growth waits rather than overtaking a cut or reaching into an unloaded chunk. */
    public static boolean canGrow(ServerLevel level, BlockPos source) {
        FleshVeinsBlockEntity first = entity(level, source);
        if (first == null) return true; // living flesh / soil starts a new root
        VeinPendingPulses index = VeinPendingPulses.get(level);
        index.remember(first);
        // Permit one bounded branch so a vein beside flesh can extend away from it.
        if (index.childCount(source, first.identity()) >= MAX_CHILDREN) return false;
        Link current = new Link(source.immutable(), first.identity());
        Set<Link> seen = new HashSet<>();
        // Leave one step for the new child when validating its eventual anchor.
        for (int i = 0; current != null && i < MAX_CHAIN - 1; i++) {
            if (!seen.add(current) || !VeinMutationEngine.loaded(level, current.pos())) return false;
            FleshVeinsBlockEntity vein = resolve(level, current);
            if (vein == null) return true; // removed/replaced parent: new root, not a new link
            VeinPendingPulses.get(level).remember(vein);
            if (VeinPendingPulses.get(level).hasPending(current.pos(), current.identity())) return false;
            current = parent(vein);
        }
        return current == null; // cap chain depth without forcing chunks
    }

    /** Follow known lineage to an ordinary nearby anchor at the root; -1 means unknown. */
    public static int lineageAnchor(ServerLevel level, BlockPos pos) {
        FleshVeinsBlockEntity first = entity(level, pos);
        if (first == null) return 0;
        Link current = new Link(pos.immutable(), first.identity());
        Set<Link> seen = new HashSet<>();
        for (int i = 0; i < MAX_CASCADE; i++) {
            if (!seen.add(current)) return 0;
            if (!VeinMutationEngine.loaded(level, current.pos())) return -1;
            FleshVeinsBlockEntity vein = resolve(level, current);
            if (vein == null) return 0;
            Link next = parent(vein);
            if (next == null) return current.pos().equals(pos) ? 0 : VeinMutationEngine.localAnchor(level, current.pos());
            if (!VeinMutationEngine.loaded(level, next.pos())) return -1;
            if (resolve(level, next) == null)
                return current.pos().equals(pos) ? 0 : VeinMutationEngine.localAnchor(level, current.pos());
            current = next;
        }
        return -1; // bounded traversal: do not destroy or grow an unverified long chain
    }

    /** Only a new cell is a child; adding a face to an existing vein does not count. */
    public static void onChildGrown(ServerLevel level, BlockPos parentPos, BlockPos childPos) {
        FleshVeinsBlockEntity child = entity(level, childPos), parent = entity(level, parentPos);
        if (child == null || parent == null) return;
        child.setParent(parentPos, parent.identity());
        VeinPendingPulses.get(level).remember(parent);
        VeinPendingPulses.get(level).remember(child);
        // Paid tiers derive from current flesh geometry on a later tick, not ancestry pulses.
        if (child.economicHiveId() != null) return;
        Link current = new Link(parentPos.immutable(), parent.identity());
        List<Link> full = new ArrayList<>(); Set<Link> seen = new HashSet<>();
        // Apply all tier increases before converting any hosts: neighbour updates may remove veins.
        for (int i = 0; current != null && i < MAX_CASCADE && seen.add(current); i++) {
            FleshVeinsBlockEntity vein = resolve(level, current);
            if (vein == null) break;
            Link next = parent(vein);
            BlockState state = level.getBlockState(current.pos());
            if (!FleshVeinsBlock.isVein(state)) break;
            int tier = FleshVeinsBlock.tierOf(state);
            if (tier < FleshVeinsBlock.MAX_TIER) {
                level.setBlock(current.pos(), state.setValue(FleshVeinsBlock.TIER, tier + 1), Block.UPDATE_ALL);
                if (tier + 1 == FleshVeinsBlock.MAX_TIER) full.add(current);
            } else full.add(current);
            current = next;
        }
        for (Link link : full) {
            FleshVeinsBlockEntity vein = resolve(level, link);
            if (vein == null) continue;
            BlockState state = level.getBlockState(link.pos());
            if (!FleshVeinsBlock.isVein(state) || FleshVeinsBlock.tierOf(state) != FleshVeinsBlock.MAX_TIER) continue;
            vein.setAbsorptionPending(true);
            retryAbsorption(level, link.pos());
        }
    }

    /** Each removed cell sends one cut impulse; it never deletes another t1 vein. */
    public static void onVeinRemoved(ServerLevel level, BlockPos pos, BlockState oldState) {
        FleshVeinsBlockEntity removed = entity(level, pos);
        if (removed == null) return;
        Link upstream = parent(removed);
        VeinPendingPulses.get(level).forget(pos, removed.identity());
        // A host can become flesh through t4, a buffer timer or tainted sludge.
        // Those conversions may remove the last face synchronously; they are not cuts.
        boolean hostBecameFlesh = false;
        for (Direction face : Direction.values()) {
            BlockPos host = pos.relative(face);
            if (MultifaceBlock.hasFace(oldState, face) && VeinMutationEngine.loaded(level, host)
                    && HiveBody.isFlesh(level.getBlockState(host))) { hostBecameFlesh = true; break; }
        }
        if (removed.economicHiveId() == null && !ABSORBING.contains(new Node(level, pos)) && !hostBecameFlesh) cut(level, upstream);
    }

    /** Each ancestor was already queued independently; no forwarding is needed. */
    public static void drainCuts(ServerLevel level, BlockPos pos) {
        FleshVeinsBlockEntity vein = entity(level, pos);
        if (vein == null) return;
        int count = VeinPendingPulses.get(level).take(pos, vein.identity());
        if (count > 0) lowerTier(level, pos, vein, count);
    }

    private static void lowerTier(ServerLevel level, BlockPos pos, FleshVeinsBlockEntity vein, int count) {
        BlockState state = level.getBlockState(pos);
        if (!FleshVeinsBlock.isVein(state)) return;
        int tier = FleshVeinsBlock.tierOf(state);
        int target = Math.max(FleshVeinsBlock.MIN_TIER, tier - count);
        if (target < FleshVeinsBlock.MAX_TIER) vein.setAbsorptionPending(false);
        if (target != tier) level.setBlock(pos, state.setValue(FleshVeinsBlock.TIER, target), Block.UPDATE_ALL);
    }

    /** Route through the persistent index, applying or queuing each ancestor independently. */
    private static void cut(ServerLevel level, @Nullable Link current) {
        VeinPendingPulses index = VeinPendingPulses.get(level);
        Set<Link> seen = new HashSet<>();
        for (int i = 0; current != null && i < MAX_CASCADE && seen.add(current); i++) {
            VeinPendingPulses.Link indexed = new VeinPendingPulses.Link(current.pos(), current.identity());
            Link next;
            if (VeinMutationEngine.loaded(level, current.pos())) {
                FleshVeinsBlockEntity vein = resolve(level, current);
                if (vein == null) { index.forget(current.pos(), current.identity()); return; }
                index.remember(vein);
                next = parent(vein);
                lowerTier(level, current.pos(), vein, 1);
            } else {
                if (!index.contains(indexed)) return; // do not guess lineage or load chunks
                VeinPendingPulses.Link savedParent = index.parent(indexed);
                next = savedParent == null ? null : new Link(savedParent.pos(), savedParent.id());
                index.enqueue(indexed, 1);
            }
            current = next;
        }
    }

    /** Retry only previously triggered t4 absorption, subject to normal hive gates in tickVein. */
    public static void retryAbsorption(ServerLevel level, BlockPos pos) {
        // Paid, incomplete and corrupt veins cannot fall back to the legacy fund.
        if (!com.carnis.mod.economy.VeinGrowthEconomy.legacyVeinAllowed(level, pos)) {
            if (com.carnis.mod.economy.VeinGrowthEconomy.owner(level, pos) != null) retryPaidAbsorption(level, pos);
            return;
        }
        FleshVeinsBlockEntity vein = entity(level, pos);
        BlockState state = level.getBlockState(pos);
        if (vein == null || !vein.absorptionPending()) return;
        if (!FleshVeinsBlock.isVein(state) || FleshVeinsBlock.tierOf(state) != FleshVeinsBlock.MAX_TIER) {
            vein.setAbsorptionPending(false); return;
        }
        List<BlockPos> hosts = new ArrayList<>();
        for (Direction face : Direction.values()) {
            if (!MultifaceBlock.hasFace(state, face)) continue;
            BlockPos hostPos = pos.relative(face);
            if (!VeinMutationEngine.loaded(level, hostPos)) return;
            BlockState host = level.getBlockState(hostPos);
            if (InfestationMappings.isReinfectableBuffer(host) || !VeinMutationEngine.eligibleHost(level, hostPos, host)) continue;
            if (VeinMutationEngine.shocked(level, hostPos)
                    || !com.carnis.mod.economy.TissueBufferEconomy.legacyMutationAllowed(level, hostPos)) return;
            hosts.add(hostPos.immutable());
        }
        if (hosts.isEmpty()) { vein.setAbsorptionPending(false); return; }
        CarnisWorldData data = CarnisWorldData.get(level);
        int converted = 0;
        List<BlockPos> madeBuffers = new ArrayList<>();
        Node node = new Node(level, pos.immutable());
        ABSORBING.add(node);
        try {
            for (BlockPos hostPos : hosts) {
                BlockState host = level.getBlockState(hostPos);
                if (InfestationMappings.isReinfectableBuffer(host) || VeinMutationEngine.shocked(level, hostPos)
                        || !com.carnis.mod.economy.TissueBufferEconomy.legacyMutationAllowed(level, hostPos)
                        || !VeinMutationEngine.eligibleHost(level, hostPos, host)) {
                    continue;
                }
                Block mapped = InfestationMappings.blockOf(InfestationMappings.familyOf(host));
                if (mapped == null) continue;
                BlockState replacement = mapped.defaultBlockState();
                boolean buffer = InfestationMappings.isBufferZone(replacement);
                if (!buffer && !data.tryConsumeBiomassPoints(BIOMASS_PER_HOST)) continue;
                boolean changed = false;
                try {
                    if (level.setBlockAndUpdate(hostPos, replacement)) {
                        changed = true;
                        converted++;
                        if (buffer) madeBuffers.add(hostPos);
                        HiveNetwork.observe(level, hostPos, replacement, true);
                        level.levelEvent(2001, hostPos, Block.getId(host));
                    }
                } finally {
                    if (!buffer && !changed) data.addBiomassPoints(BIOMASS_PER_HOST);
                }
            }
        } finally {
            ABSORBING.remove(node);
        }
        FleshVeinsBlockEntity remainingVein = entity(level, pos);
        if (remainingVein == vein) vein.setAbsorptionPending(converted < hosts.size());
        for (BlockPos host : madeBuffers) VeinMutationEngine.observeCreatedBuffer(level, host, pos, false);
        if (converted > 0) {
            level.playSound(null, pos, ModSounds.HIVE_SPREAD.get(), SoundSource.BLOCKS, 0.8F, 0.7F);
            ModMessages.sendToPlayersInLevel(level);
        }
    }
    /** One eligible buffer conversion per attempt; unsupported host families remain pending. */
    private static void retryPaidAbsorption(ServerLevel level, BlockPos pos) {
        if (VeinMutationEngine.shocked(level, pos)) return;
        FleshVeinsBlockEntity vein = entity(level, pos);
        BlockState state = level.getBlockState(pos);
        if (vein == null || !vein.absorptionPending()) return;
        if (!FleshVeinsBlock.isVein(state) || FleshVeinsBlock.tierOf(state) != FleshVeinsBlock.MAX_TIER) {
            vein.setAbsorptionPending(false); return;
        }
        boolean remaining = false;
        for (Direction face : Direction.values()) {
            if (!MultifaceBlock.hasFace(state, face)) continue;
            BlockPos hostPos = pos.relative(face);
            if (!VeinMutationEngine.loaded(level, hostPos)) return;
            BlockState host = level.getBlockState(hostPos);
            if (InfestationMappings.isReinfectableBuffer(host) || !VeinMutationEngine.eligibleHost(level, hostPos, host)) continue;
            if (VeinMutationEngine.shocked(level, hostPos)) return;
            remaining = true;
            Block mapped = InfestationMappings.blockOf(InfestationMappings.familyOf(host));
            if (mapped == null) continue; // flesh output needs its own crash/identity protocol
            BlockState replacement = mapped.defaultBlockState();
            Node node = new Node(level, pos.immutable());
            ABSORBING.add(node);
            boolean converted;
            try {
                converted = com.carnis.mod.economy.AbsorbBufferEconomy.convert(level, pos, face, host, replacement,
                        () -> VeinMutationEngine.loaded(level, hostPos) && !VeinMutationEngine.shocked(level, pos)
                                && !VeinMutationEngine.shocked(level, hostPos)
                                && host.equals(level.getBlockState(hostPos)) && VeinMutationEngine.eligibleHost(level, hostPos, host)
                                && !InfestationMappings.isReinfectableBuffer(host)
                                && InfestationMappings.blockOf(InfestationMappings.familyOf(host)) == mapped);
            } finally { ABSORBING.remove(node); }
            if (converted) {
                HiveNetwork.observe(level, hostPos, replacement, true);
                VeinMutationEngine.observeCreatedBuffer(level, hostPos, pos, true);
                level.levelEvent(2001, hostPos, Block.getId(host));
                level.playSound(null, pos, ModSounds.HIVE_SPREAD.get(), SoundSource.BLOCKS, 0.8F, 0.7F);
                ModMessages.sendToPlayersInLevel(level);
            }
            return;
        }
        if (!remaining && entity(level, pos) == vein) vein.setAbsorptionPending(false);
    }

}
