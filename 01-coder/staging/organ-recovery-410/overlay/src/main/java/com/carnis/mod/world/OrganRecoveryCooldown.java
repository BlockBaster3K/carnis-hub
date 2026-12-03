package com.carnis.mod.world;

import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.entity.CerebralNexusEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.saveddata.SavedData;
import javax.annotation.Nullable;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** Per-dimension, per-owner and per-organ deadlines. Game time continues across unloads. */
public final class OrganRecoveryCooldown extends SavedData {
    public enum Kind { SENTINEL, EYE, ALL_SEEING_EYE, PILLAR, DOME, SPIRE, POOL, MAW }
    private static final long DELAY = 1200L;
    private record Key(String owner, Kind kind) { }
    private record Owners(@Nullable BlockPos heart, @Nullable UUID nexus) { }
    private final Map<Key, Long> deadlines = new HashMap<>();

    public static OrganRecoveryCooldown get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(OrganRecoveryCooldown::load, OrganRecoveryCooldown::new, "carnis_organ_recovery");
    }
    public static OrganRecoveryCooldown load(CompoundTag tag) {
        OrganRecoveryCooldown data = new OrganRecoveryCooldown();
        ListTag entries = tag.getList("Entries", Tag.TAG_COMPOUND);
        for (int i = 0; i < entries.size(); i++) {
            CompoundTag entry = entries.getCompound(i);
            try {
                String owner = entry.getString("Owner");
                if (!owner.isEmpty()) data.deadlines.merge(new Key(owner, Kind.valueOf(entry.getString("Kind"))),
                        entry.getLong("Until"), Math::max);
            } catch (IllegalArgumentException ignored) { }
        }
        return data;
    }
    @Override public CompoundTag save(CompoundTag tag) {
        ListTag entries = new ListTag();
        deadlines.forEach((key, time) -> {
            CompoundTag entry = new CompoundTag(); entry.putString("Owner", key.owner());
            entry.putString("Kind", key.kind().name()); entry.putLong("Until", time); entries.add(entry);
        });
        tag.put("Entries", entries); return tag;
    }
    private static String heartKey(BlockPos pos) { return "h:" + pos.asLong(); }
    private static String nexusKey(UUID id) { return "n:" + id; }

    private static Owners owners(ServerLevel level, BlockPos origin, @Nullable BlockPos explicitHeart, @Nullable UUID explicitNexus) {
        BlockPos heartPos = explicitHeart;
        PulsingHeartBlockEntity heart = heartPos != null && level.hasChunkAt(heartPos)
                && level.getBlockEntity(heartPos) instanceof PulsingHeartBlockEntity h ? h : null;
        if (heartPos == null) {
            heart = HiveNetwork.nearestHeart(level, origin, 32);
            if (heart != null) heartPos = heart.getBlockPos().immutable();
            else {
                // An indexed but unloaded heart is still a known owner: do not load its chunk.
                heartPos = HiveNetwork.get(level).positions(HiveNetwork.Kind.HEART, origin, 32).stream()
                        .min(java.util.Comparator.comparingDouble((BlockPos p) -> p.distSqr(origin))
                                .thenComparingLong(BlockPos::asLong)).orElse(null);
            }
        }
        UUID nexus = explicitNexus;
        if (nexus == null && heart != null) {
            // Prefer the persisted identity: an absent controller may be unloaded.
            UUID saved = heart.savedCommandingNexus();
            if (saved != null) nexus = saved;
            else {
                CerebralNexusEntity controller = HiveCommand.resolveNexus(level, heartPos, null);
                if (controller != null) { nexus = controller.getUUID(); heart.setCommandingNexus(nexus); }
            }
        }
        if (nexus == null && heart == null) {
            CerebralNexusEntity controller = HiveCommand.resolveNexus(level, heartPos != null ? heartPos : origin, null);
            if (controller != null) nexus = controller.getUUID();
        }
        return new Owners(heartPos, nexus);
    }
    public static void destroyed(ServerLevel level, Kind kind, BlockPos origin, @Nullable BlockPos heart, @Nullable UUID nexus) {
        Owners owner = owners(level, origin, heart, nexus);
        OrganRecoveryCooldown data = get(level);
        long now = level.getGameTime();
        data.deadlines.entrySet().removeIf(e -> e.getValue() <= now);
        if (owner.heart() != null) data.deadlines.merge(new Key(heartKey(owner.heart()), kind), now + DELAY, Math::max);
        if (owner.nexus() != null) data.deadlines.merge(new Key(nexusKey(owner.nexus()), kind), now + DELAY, Math::max);
        data.setDirty();
    }
    public static boolean ready(ServerLevel level, BlockPos origin, Kind kind) {
        OrganRecoveryCooldown data = get(level); long now = level.getGameTime();
        if (data.deadlines.isEmpty() || data.deadlines.entrySet().stream()
                .noneMatch(e -> e.getKey().kind() == kind && e.getValue() > now)) return true;
        Owners owner = owners(level, origin, null, null);
        return (owner.heart() == null || data.deadlines.getOrDefault(new Key(heartKey(owner.heart()), kind), 0L) <= now)
                && (owner.nexus() == null || data.deadlines.getOrDefault(new Key(nexusKey(owner.nexus()), kind), 0L) <= now);
    }
    /** Preserve pending heart deadlines if that heart becomes subordinate to a new Nexus. */
    public static void bind(ServerLevel level, BlockPos heart, UUID nexus) {
        OrganRecoveryCooldown data = get(level); long now = level.getGameTime(); boolean changed = false;
        for (Kind kind : Kind.values()) {
            long until = data.deadlines.getOrDefault(new Key(heartKey(heart), kind), 0L);
            Key dest = new Key(nexusKey(nexus), kind);
            if (until > now && until > data.deadlines.getOrDefault(dest, 0L)) { data.deadlines.put(dest, until); changed = true; }
        }
        if (changed) data.setDirty();
    }
    @Nullable private static Kind kind(BlockState state) {
        if (state.is(ModBlocks.HIVE_EYE.get())) return Kind.EYE;
        if (state.is(ModBlocks.ALL_SEEING_EYE.get())) return Kind.ALL_SEEING_EYE;
        if (state.is(ModBlocks.NERVE_PILLAR.get())) return Kind.PILLAR;
        if (state.is(ModBlocks.NERVE_DOME_CORE.get())) return Kind.DOME;
        if (state.is(ModBlocks.SENTINEL_SPIRE.get())) return Kind.SPIRE;
        if (state.is(ModBlocks.STOMACH_POOL.get())) return Kind.POOL;
        if (state.is(ModBlocks.ABYSSAL_MAW.get())) return Kind.MAW;
        return null;
    }
    public static void removed(ServerLevel level, BlockPos pos, BlockState state, BlockState next) {
        Kind type = kind(state);
        if (type == null || state.is(next.getBlock())) return;
        // Expected in-place upgrades are not destruction of the preceding organ.
        if (type == Kind.EYE && next.is(ModBlocks.ALL_SEEING_EYE.get())
                || type == Kind.PILLAR && next.is(ModBlocks.NERVE_DOME_CORE.get())
                || type == Kind.POOL && next.is(ModBlocks.ABYSSAL_MAW.get())) return;
        destroyed(level, type, pos, null, null);
    }
}
