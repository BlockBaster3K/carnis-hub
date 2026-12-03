package com.carnis.mod.world;

import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.world.infection.InfectionTickQueue;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.saveddata.SavedData;
import java.util.*;

/** Persisted, per-dimension position index. Only known positions are visited; no voxel scans. */
public final class HiveNetwork extends SavedData {
    public enum Kind { INFECTION, EYE, POOL, PILLAR, MAW, ALL_SEEING_EYE, DOME, SPIRE, WHIP, HEART, REMAINS,
                      SYNAPTIC_PYLON, RIB_BARRICADE,
                      SPORE_CANOPY, VEIN_SOIL_ANCHOR }
    private final EnumMap<Kind, Map<Long, Set<Long>>> byChunk = new EnumMap<>(Kind.class);
    private final Set<UUID> deadSentinels = new HashSet<>();
    public HiveNetwork() { for (Kind k : Kind.values()) byChunk.put(k, new HashMap<>()); }
    public static HiveNetwork get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(HiveNetwork::load, HiveNetwork::new, "carnis_hive_network");
    }
    public static HiveNetwork load(CompoundTag tag) {
        HiveNetwork data = new HiveNetwork();
        for (Kind k : Kind.values()) for (long packed : tag.getLongArray(k.name())) data.put(k, BlockPos.of(packed), true);
        var dead = tag.getList("DeadSentinels", net.minecraft.nbt.Tag.TAG_STRING);
        for (int i = 0; i < dead.size(); i++) {
            try { data.deadSentinels.add(UUID.fromString(dead.getString(i))); } catch (IllegalArgumentException ignored) { }
        }
        return data;
    }
    @Override public CompoundTag save(CompoundTag tag) {
        for (Kind k : Kind.values()) {
            List<Long> list = new ArrayList<>();
            byChunk.get(k).values().forEach(list::addAll);
            tag.putLongArray(k.name(), list);
        }
        var dead = new net.minecraft.nbt.ListTag();
        deadSentinels.forEach(id -> dead.add(net.minecraft.nbt.StringTag.valueOf(id.toString())));
        tag.put("DeadSentinels", dead);
        return tag;
    }
    public void noteSentinelDeath(UUID id) { if (deadSentinels.add(id)) setDirty(); }
    public boolean consumeSentinelDeath(UUID id) { boolean found = deadSentinels.remove(id); if (found) setDirty(); return found; }
    private boolean put(Kind kind, BlockPos pos, boolean present) {
        long chunk = new ChunkPos(pos).toLong();
        Map<Long, Set<Long>> map = byChunk.get(kind);
        if (present) return map.computeIfAbsent(chunk, k -> new HashSet<>()).add(pos.asLong());
        Set<Long> entries = map.get(chunk);
        if (entries == null || !entries.remove(pos.asLong())) return false;
        if (entries.isEmpty()) map.remove(chunk);
        return true;
    }
    public static void observe(ServerLevel level, BlockPos pos, BlockState state, boolean present) {
        HiveNetwork index = get(level);
        for (Kind kind : Kind.values()) {
            boolean matches = switch (kind) {
                case INFECTION -> InfectionTickQueue.isInfectionSource(state);
                case EYE -> state.is(ModBlocks.HIVE_EYE.get());
                case POOL -> state.is(ModBlocks.STOMACH_POOL.get());
                case PILLAR -> state.is(ModBlocks.NERVE_PILLAR.get());
                case MAW -> state.is(ModBlocks.ABYSSAL_MAW.get());
                case ALL_SEEING_EYE -> state.is(ModBlocks.ALL_SEEING_EYE.get());
                case DOME -> state.is(ModBlocks.NERVE_DOME_CORE.get());
                case SPIRE -> state.is(ModBlocks.SENTINEL_SPIRE.get());
                case WHIP -> state.is(ModBlocks.THORN_WHIP.get());
                case HEART -> state.is(ModBlocks.PULSING_HEART.get());
                case REMAINS -> state.is(ModBlocks.BIOMASS_REMAINS.get());
                case SYNAPTIC_PYLON -> state.is(ModBlocks.SYNAPTIC_PYLON.get());
                case RIB_BARRICADE -> state.is(ModBlocks.RIB_BARRICADE.get());
                // SPORE_CANOPY привязан к блоку Споровика (ТЗ 2026-12-01: исполин стал GeckoLib-блоком).
                case SPORE_CANOPY -> state.is(ModBlocks.SPORE_BLOOMER.get());
                case VEIN_SOIL_ANCHOR -> state.is(ModBlocks.VEINED_SOIL.get());
            };
            if (matches && index.put(kind, pos, present)) {
                index.setDirty();
                if (kind == Kind.INFECTION) for (PulsingHeartBlockEntity heart : nearbyHearts(level, pos, 32)) heart.observeInfection(pos, present);
            }
        }
    }
    /** Register a bounded batch of world-generated tissue after its chunk is live. */
    public static void registerGenerated(ServerLevel level, BlockPos origin, List<BlockPos> positions) {
        HiveNetwork index = get(level);
        List<PulsingHeartBlockEntity> hearts = nearbyHearts(level, origin, 40);
        boolean changed = false;
        for (BlockPos pos : positions) {
            if (!level.hasChunkAt(pos) || !InfectionTickQueue.isInfectionSource(level.getBlockState(pos))) continue;
            changed |= index.put(Kind.INFECTION, pos, true);
            for (PulsingHeartBlockEntity heart : hearts) heart.observeInfection(pos, true);
        }
        if (changed) index.setDirty();
    }
    public List<BlockPos> positions(Kind kind, BlockPos origin, int radius) {
        List<BlockPos> found = new ArrayList<>();
        int minX = (origin.getX() - radius) >> 4, maxX = (origin.getX() + radius) >> 4;
        int minZ = (origin.getZ() - radius) >> 4, maxZ = (origin.getZ() + radius) >> 4;
        for (int x = minX; x <= maxX; x++) for (int z = minZ; z <= maxZ; z++) {
            Set<Long> set = byChunk.get(kind).get(ChunkPos.asLong(x, z));
            if (set == null) continue;
            for (long packed : set) {
                BlockPos p = BlockPos.of(packed);
                if (p.distSqr(origin) <= (double) radius * radius) found.add(p);
            }
        }
        return found;
    }

    /** Есть ли хоть одна известная позиция Kind в радиусе — без аллокаций списка. */
    public boolean anyWithin(Kind kind, BlockPos origin, int radius) {
        int minX = (origin.getX() - radius) >> 4, maxX = (origin.getX() + radius) >> 4;
        int minZ = (origin.getZ() - radius) >> 4, maxZ = (origin.getZ() + radius) >> 4;
        double radiusSquared = (double) radius * radius;
        Map<Long, Set<Long>> map = byChunk.get(kind);
        for (int x = minX; x <= maxX; x++) {
            for (int z = minZ; z <= maxZ; z++) {
                Set<Long> set = map.get(ChunkPos.asLong(x, z));
                if (set == null) continue;
                for (long packed : set) {
                    BlockPos p = BlockPos.of(packed);
                    if (p.distSqr(origin) <= radiusSquared) return true;
                }
            }
        }
        return false;
    }

    /**
     * A live vein anchor is living, ossified or fireproof flesh, or active veined soil. Soil has a
     * separate index so it does not become flesh for heart/feeding systems.
     * Returns 1 when found, -1 when unloaded chunks make absence uncertain,
     * otherwise 0. Existing worlds lazily discover soil not yet indexed.
     */
    public int liveFleshAnchor(ServerLevel level, BlockPos origin, int radius) {
        int minX = (origin.getX() - radius) >> 4, maxX = (origin.getX() + radius) >> 4;
        int minZ = (origin.getZ() - radius) >> 4, maxZ = (origin.getZ() + radius) >> 4;
        int y = Math.max(level.getMinBuildHeight(), Math.min(level.getMaxBuildHeight() - 1, origin.getY()));
        boolean unknown = false;
        for (int x = minX; x <= maxX; x++) {
            for (int z = minZ; z <= maxZ; z++) {
                if (!level.hasChunkAt(new BlockPos(x << 4, y, z << 4))) unknown = true;
            }
        }
        double radiusSquared = (double) radius * radius;
        for (Kind kind : new Kind[]{Kind.INFECTION, Kind.VEIN_SOIL_ANCHOR}) {
            Map<Long, Set<Long>> anchors = byChunk.get(kind);
            for (int x = minX; x <= maxX; x++) {
                for (int z = minZ; z <= maxZ; z++) {
                    Set<Long> set = anchors.get(ChunkPos.asLong(x, z));
                    if (set == null) continue;
                    for (long packed : set) {
                        BlockPos pos = BlockPos.of(packed);
                        if (pos.distSqr(origin) > radiusSquared) continue;
                        if (!level.hasChunkAt(pos)) { unknown = true; continue; }
                        BlockState state = level.getBlockState(pos);
                        if ((kind == Kind.INFECTION && (state.is(ModBlocks.LIVING_FLESH.get())
                                || state.is(ModBlocks.OSSIFIED_FLESH.get()) || state.is(ModBlocks.FIREPROOF_FLESH.get()))
                                || kind == Kind.VEIN_SOIL_ANCHOR && state.is(ModBlocks.VEINED_SOIL.get()))
                                && state.isSolidRender(level, pos)) return 1;
                    }
                }
            }
        }
        // Worlds saved before soil became an anchor have no soil index yet.
        // Lazily discover only a bounded radius, never force-load chunks.
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        for (int dx = -radius; dx <= radius; dx++) {
            for (int dy = -radius; dy <= radius; dy++) {
                for (int dz = -radius; dz <= radius; dz++) {
                    if (dx * dx + dy * dy + dz * dz > radius * radius) continue;
                    cursor.set(origin.getX() + dx, origin.getY() + dy, origin.getZ() + dz);
                    if (level.isOutsideBuildHeight(cursor) || !level.hasChunkAt(cursor)) continue;
                    BlockState state = level.getBlockState(cursor);
                    if (state.is(ModBlocks.VEINED_SOIL.get()) && state.isSolidRender(level, cursor)) {
                        observe(level, cursor, state, true);
                        return 1;
                    }
                }
            }
        }
        return unknown ? -1 : 0;
    }
    public static List<PulsingHeartBlockEntity> nearbyHearts(ServerLevel level, BlockPos origin, int radius) {
        // 2026-11-29: ищем сердца по индексу, а не перебором всех блок-сущностей
        // 25–81 чанков: в плоти сидит FleshTransitionBlockEntity, и старый скан
        // делал каждый randomTick плоти квадратичным по размеру Улья.
        List<PulsingHeartBlockEntity> result = new ArrayList<>();
        for (BlockPos p : get(level).positions(Kind.HEART, origin, radius)) {
            if (!level.hasChunkAt(p)) continue;
            if (level.getBlockEntity(p) instanceof PulsingHeartBlockEntity heart) result.add(heart);
        }
        return result;
    }
    public static PulsingHeartBlockEntity nearestHeart(ServerLevel level, BlockPos pos, int radius) {
        return nearbyHearts(level, pos, radius).stream().min(Comparator.comparingDouble(h -> h.getBlockPos().distSqr(pos))).orElse(null);
    }
    public static BlockPos nearestLoaded(ServerLevel level, Kind kind, BlockPos pos, int radius) {
        BlockPos best = null; double distance = Double.MAX_VALUE;
        for (BlockPos p : get(level).positions(kind, pos, radius)) {
            if (!level.hasChunkAt(p)) continue;
            BlockState state = level.getBlockState(p);
            boolean valid = switch(kind) {
                case INFECTION -> InfectionTickQueue.isInfectionSource(state);
                case EYE -> state.is(ModBlocks.HIVE_EYE.get());
                case POOL -> state.is(ModBlocks.STOMACH_POOL.get());
                case PILLAR -> state.is(ModBlocks.NERVE_PILLAR.get());
                case MAW -> state.is(ModBlocks.ABYSSAL_MAW.get());
                case ALL_SEEING_EYE -> state.is(ModBlocks.ALL_SEEING_EYE.get());
                case DOME -> state.is(ModBlocks.NERVE_DOME_CORE.get());
                case SPIRE -> state.is(ModBlocks.SENTINEL_SPIRE.get());
                case WHIP -> state.is(ModBlocks.THORN_WHIP.get());
                case HEART -> state.is(ModBlocks.PULSING_HEART.get());
                case REMAINS -> state.is(ModBlocks.BIOMASS_REMAINS.get());
                case SYNAPTIC_PYLON -> state.is(ModBlocks.SYNAPTIC_PYLON.get());
                case RIB_BARRICADE -> state.is(ModBlocks.RIB_BARRICADE.get());
                case SPORE_CANOPY -> state.is(ModBlocks.SPORE_BLOOMER.get());
                case VEIN_SOIL_ANCHOR -> state.is(ModBlocks.VEINED_SOIL.get());
            };
            if (!valid) { get(level).put(kind, p, false); get(level).setDirty(); continue; }
            double d = p.distSqr(pos); if (d < distance) { best = p; distance = d; }
        }
        return best;
    }
    /** Ближайшая известная позиция среди нескольких видов структур; пропускает незагруженные. */
    public static BlockPos nearestLoadedAny(ServerLevel level, BlockPos pos, int radius, Kind... kinds) {
        BlockPos best = null; double distance = Double.MAX_VALUE;
        for (Kind kind : kinds) {
            BlockPos found = nearestLoaded(level, kind, pos, radius);
            if (found == null) continue;
            double d = found.distSqr(pos); if (d < distance) { best = found; distance = d; }
        }
        return best;
    }

    /**
     * 3.18.3: живой ли есть в измерении пульсирующее сердце.
     *
     * <p>Вопрос «есть ли сердце» закрыт индексом индекса: записи о сердцах
     * крошечны и редки, поэтому проверяем их все. Загруженные чанки
     * верифицируются и протухшие записи отсеиваются; незагруженные — считаем
     * сердцем (доверяем сохранённому индексу), иначе сердце в выгруженном
     * месте выключило бы плоть по всему измерению.
     */
    public boolean hasLiveHeart(ServerLevel level) {
        java.util.Map<Long, java.util.Set<Long>> hearts = byChunk.get(Kind.HEART);
        if (hearts.isEmpty()) return false;
        java.util.List<Long> all = new java.util.ArrayList<>();
        hearts.values().forEach(all::addAll);
        boolean unloaded = false;
        for (long packed : all) {
            BlockPos p = BlockPos.of(packed);
            if (!level.hasChunkAt(p)) {
                unloaded = true;
                continue;
            }
            if (level.getBlockState(p).is(ModBlocks.PULSING_HEART.get())) return true;
            if (put(Kind.HEART, p, false)) setDirty();
        }
        return unloaded;
    }

    /** Статический фасад для движка распространения плоти. */
    public static boolean heartAlive(ServerLevel level) {
        return get(level).hasLiveHeart(level);
    }

    /** Удалить запись Исполина (купол разрушен/протух). @return true, если запись была. */
    public static boolean removeSporeCanopy(ServerLevel level, BlockPos core) {
        HiveNetwork index = get(level);
        if (index.put(Kind.SPORE_CANOPY, core.immutable(), false)) { index.setDirty(); return true; }
        return false;
    }

    /** Есть ли рядом с точкой купол Спорового Исполина. */
    public static boolean sporeCanopyNear(ServerLevel level, BlockPos pos, int radius) {
        return !get(level).positions(Kind.SPORE_CANOPY, pos, radius).isEmpty();
    }

    public static boolean shielded(ServerLevel level, BlockPos pos) {
        BlockPos pillar = nearestLoaded(level, Kind.PILLAR, pos, 32);
        if (pillar == null) return false;
        if (level.getBlockEntity(pillar) instanceof com.carnis.mod.block.entity.NervePillarBlockEntity organ) organ.discharge(level);
        return true;
    }
}
