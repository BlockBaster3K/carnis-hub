package com.carnis.mod.world.infection;

import com.carnis.mod.block.FleshVeinsBlock;
import com.carnis.mod.block.entity.FleshVeinsBlockEntity;
import com.carnis.mod.init.ModSounds;
import com.carnis.mod.network.ModMessages;
import com.carnis.mod.world.CarnisWorldData;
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

/** Growth follows recorded parent links, not unrelated veins in a geometric radius. */
public final class VeinTierEngine {
    private static final int MAX_CASCADE = 24;
    private static final long BIOMASS_PER_HOST = 5L;
    private record Link(BlockPos pos, UUID identity) { }
    private record Node(ServerLevel level, BlockPos pos) { }
    // Synchronous neighbour updates can remove the vein when its host becomes flesh.
    private static final Set<Node> ABSORBING = new HashSet<>();
    private VeinTierEngine() { }

    @Nullable private static FleshVeinsBlockEntity entity(ServerLevel level, BlockPos pos) {
        return VeinMutationEngine.loaded(level, pos)
                && level.getBlockEntity(pos) instanceof FleshVeinsBlockEntity vein ? vein : null;
    }
    @Nullable private static Link parent(FleshVeinsBlockEntity vein) {
        return vein.parentPos() == null || vein.parentIdentity() == null ? null
                : new Link(vein.parentPos(), vein.parentIdentity());
    }
    @Nullable private static FleshVeinsBlockEntity resolve(ServerLevel level, Link link) {
        if (link == null) return null;
        FleshVeinsBlockEntity vein = entity(level, link.pos());
        return vein != null && link.identity().equals(vein.identity()) ? vein : null;
    }

    /** The child is a newly placed vein, never just an extra face. */
    public static void onChildGrown(ServerLevel level, BlockPos parentPos, BlockPos childPos) {
        FleshVeinsBlockEntity child = entity(level, childPos);
        FleshVeinsBlockEntity parent = entity(level, parentPos);
        if (child == null || parent == null) return; // growth from flesh is a new root
        child.setParent(parentPos, parent.identity());
        propagate(level, new Link(parentPos.immutable(), parent.identity()), 1, MAX_CASCADE, false);
    }

    /** Called before the removed vein's block entity is discarded. */
    public static void onChildCut(ServerLevel level, BlockPos pos) {
        FleshVeinsBlockEntity removed = entity(level, pos);
        if (removed == null) return;
        VeinPendingPulses.get(level).discard(pos, removed.identity());
        if (ABSORBING.contains(new Node(level, pos))) return;
        long weight = removed.descendants() == Long.MAX_VALUE ? Long.MAX_VALUE : removed.descendants() + 1;
        propagate(level, parent(removed), -weight, MAX_CASCADE, false);
    }

    /** Drain a bounded number of ordered pulses when a formerly unloaded vein can tick. */
    public static void drain(ServerLevel level, BlockPos pos) {
        for (int i = 0; i < 32; i++) {
            FleshVeinsBlockEntity vein = entity(level, pos);
            if (vein == null) return;
            UUID id = vein.identity();
            VeinPendingPulses.Pulse pulse = VeinPendingPulses.get(level).poll(pos, id);
            if (pulse == null) return;
            propagate(level, new Link(pos.immutable(), id), pulse.delta(), pulse.remaining(), true);
        }
    }

    private static void propagate(ServerLevel level, @Nullable Link current, long delta, int remaining, boolean drainingFirst) {
        while (current != null && remaining-- > 0) {
            VeinPendingPulses pending = VeinPendingPulses.get(level);
            if (!VeinMutationEngine.loaded(level, current.pos())
                    || (!drainingFirst && pending.hasPending(current.pos(), current.identity()))) {
                pending.enqueue(current.pos(), current.identity(), delta, remaining + 1);
                return;
            }
            drainingFirst = false;
            FleshVeinsBlockEntity vein = resolve(level, current);
            if (vein == null) return; // replaced block cannot inherit old pulses
            Link next = parent(vein);
            vein.addDescendants(delta);
            BlockState state = level.getBlockState(current.pos());
            if (!FleshVeinsBlock.isVein(state)) return;
            int tier = FleshVeinsBlock.tierOf(state);
            if (delta > 0) {
                if (tier < FleshVeinsBlock.MAX_TIER)
                    level.setBlock(current.pos(), state.setValue(FleshVeinsBlock.TIER, tier + 1), Block.UPDATE_ALL);
                else absorbHosts(level, current.pos(), state);
            } else {
                int target = (int) Math.max(FleshVeinsBlock.MIN_TIER, (long) tier + delta);
                if (tier != target) level.setBlock(current.pos(), state.setValue(FleshVeinsBlock.TIER, target), Block.UPDATE_ALL);
            }
            current = next;
        }
    }

    /** Convert all eligible faces, excluding already infected buffers and preserving world lighting. */
    private static void absorbHosts(ServerLevel level, BlockPos pos, BlockState vein) {
        List<BlockPos> hosts = new ArrayList<>();
        for (Direction face : Direction.values()) {
            if (!MultifaceBlock.hasFace(vein, face)) continue;
            BlockPos hostPos = pos.relative(face);
            // Never load chunks or partially decide which attached faces exist.
            if (!VeinMutationEngine.loaded(level, hostPos)) return;
            BlockState host = level.getBlockState(hostPos);
            if (!VeinMutationEngine.shocked(level, hostPos)
                    && !InfestationMappings.isReinfectableBuffer(host)
                    && VeinMutationEngine.eligibleHost(level, hostPos, host)) hosts.add(hostPos.immutable());
        }
        if (hosts.isEmpty()) return;
        CarnisWorldData data = CarnisWorldData.get(level);
        long cost = BIOMASS_PER_HOST * hosts.size();
        if (!data.tryConsumeBiomassPoints(cost)) return;
        long refunds = 0;
        Node node = new Node(level, pos.immutable());
        ABSORBING.add(node);
        try {
            for (BlockPos hostPos : hosts) {
                BlockState host = level.getBlockState(hostPos);
                if (InfestationMappings.isReinfectableBuffer(host)
                        || VeinMutationEngine.shocked(level, hostPos)
                        || !VeinMutationEngine.eligibleHost(level, hostPos, host)) {
                    refunds += BIOMASS_PER_HOST;
                    continue;
                }
                BlockState replacement = InfestationMappings.conversionTarget(data, level.random, host);
                if (!level.setBlockAndUpdate(hostPos, replacement)) refunds += BIOMASS_PER_HOST;
                else level.levelEvent(2001, hostPos, Block.getId(host));
            }
        } finally {
            ABSORBING.remove(node);
            if (refunds > 0) data.addBiomassPoints(refunds);
        }
        if (refunds < cost) {
            level.playSound(null, pos, ModSounds.HIVE_SPREAD.get(), SoundSource.BLOCKS, 0.8F, 0.7F);
            ModMessages.sendToPlayersInLevel(level);
        }
    }
}
