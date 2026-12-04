package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.ParasiticTendrilEntity;
import com.carnis.mod.init.ModEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BiomeTags;
import net.minecraft.world.Difficulty;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.animal.Animal;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Ночная вылазка щупалец: редко, группами по 1–2 особи. */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class InfectionEvents {
    private static final long INTERVAL_TICKS = 600L;
    /**
     * Шанс, что за одну проверку (раз в 30 секунд) вообще разрешится попытка
     * нереста щупалец (2026-11-29). Эффективно: одна группа раз в ~2 минуты
     * вместо попытки каждые 30 секунд. По решению заказчика первый спавн
     * таймером не ограничен — просто урезан общий шанс; «ивент» заражения на
     * поверхности стартует не слишком быстро.
     */
    private static final float SPAWN_CHANCE = 0.25F;
    /** Размер группы щупалец: 1–2 особи (2026-11-29). */
    private static final int GROUP_MIN = 1;
    private static final int GROUP_MAX = 2;
    private static final int ATTEMPTS = 12;
    private static final int RADIUS = 16;
    /** Насколько близко к первому щупальцу ставится второе (группа, не разброс). */
    private static final int GROUP_SPREAD = 3;

    private InfectionEvents() { }

    @SubscribeEvent
    public static void onLevelTick(TickEvent.LevelTickEvent event) {
        if (event.phase != TickEvent.Phase.END || !(event.level instanceof ServerLevel level)
                || level.getGameTime() % INTERVAL_TICKS != 0
                || !level.getGameRules().getBoolean(GameRules.RULE_DOMOBSPAWNING)
                || level.getDifficulty() == Difficulty.PEACEFUL
                || !level.dimensionType().hasSkyLight()) return;

        long dayTime = Math.floorMod(level.getDayTime(), 24000L);
        if (dayTime < 13000L || dayTime >= 23000L) return;

        // Урезанный шанс появления: без таймера до первого нереста — просто редко.
        if (level.random.nextFloat() >= SPAWN_CHANCE) return;

        // Reservoir sampling chooses uniformly without allocating a full candidate list.
        // This traverses loaded entities only once per interval, never loads chunks.
        Animal chosen = null;
        int seen = 0;
        for (Entity entity : level.getAllEntities()) {
            if (!(entity instanceof Animal animal) || !animal.isAlive()
                    || !"minecraft".equals(BuiltInRegistries.ENTITY_TYPE.getKey(animal.getType()).getNamespace())) continue;
            if (level.random.nextInt(++seen) == 0) chosen = animal;
        }
        if (chosen == null || !level.hasChunkAt(chosen.blockPosition())) return;

        // Группа: первая особь — свободно, вторая — вплотную к ней.
        if (!seedAreaAvailable(level, chosen.blockPosition())) return;
        ParasiticTendrilEntity first = trySpawnTendril(level, chosen, true, null);
        if (first == null) return;
        java.util.UUID source = first.getUUID();
        first.getPersistentData().putUUID(com.carnis.mod.economy.HiveFocusGame.NATURAL_SOURCE, source);
        int groupSize = GROUP_MIN + level.random.nextInt(GROUP_MAX - GROUP_MIN + 1);
        for (int member = 1; member < groupSize; member++) {
            ParasiticTendrilEntity next = trySpawnTendril(level, chosen, false, first.blockPosition());
            if (next != null) next.getPersistentData().putUUID(com.carnis.mod.economy.HiveFocusGame.NATURAL_SOURCE, source);
        }
        CarnisMod.LOGGER.info("[CarnisEconomy] event=natural_seed_group source={} pos={} size_requested={}", source, first.blockPosition(), groupSize);
    }

    /**
     * Одна попытка нереста одного щупальца.
     *
     * @param near null — свободная особь вокруг животного; иначе — вплотную к этой точке (второй член группы)
     * @return позиция заспавненного щупальца или null, если места не нашлось
     */
    private static ParasiticTendrilEntity trySpawnTendril(ServerLevel level, Animal chosen, boolean requireNoTendrilInChunk, BlockPos near) {
        BlockPos anchor = near != null ? near : chosen.blockPosition();
        int radius = near != null ? GROUP_SPREAD : RADIUS;
        for (int i = 0; i < ATTEMPTS; i++) {
            int dx = level.random.nextInt(radius * 2 + 1) - radius;
            int dz = level.random.nextInt(radius * 2 + 1) - radius;
            if (dx * dx + dz * dz > radius * radius) continue;
            BlockPos column = anchor.offset(dx, 0, dz);
            if (!level.hasChunkAt(column)) continue;
            BlockPos pos = level.getHeightmapPos(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, column);
            if (!level.hasChunkAt(pos) || level.isOutsideBuildHeight(pos)
                    || !level.getBiome(pos).is(BiomeTags.IS_OVERWORLD)
                    || (near == null && Vec3.atBottomCenterOf(pos).distanceToSqr(chosen.position()) > (double) RADIUS * RADIUS)
                    || (requireNoTendrilInChunk && containsTendril(level, new ChunkPos(pos)))
                    || !ModEntities.canSpawnTendril(ModEntities.PARASITIC_TENDRIL.get(), level,
                            MobSpawnType.NATURAL, pos, level.random)) continue;
            AABB bounds = ModEntities.PARASITIC_TENDRIL.get().getDimensions()
                    .makeBoundingBox(pos.getX() + .5D, pos.getY(), pos.getZ() + .5D);
            if (!level.noCollision(bounds) || !level.getFluidState(pos).isEmpty()) continue;
            // EntityType.spawn performs normal entity initialization and insertion.
            ParasiticTendrilEntity spawned = ModEntities.PARASITIC_TENDRIL.get().spawn(level, pos, MobSpawnType.NATURAL);
            if (spawned != null) return spawned;
        }
        return null;
    }

    /** No forced loading and no guessing near an unloaded chunk or recorded focus. */
    private static boolean seedAreaAvailable(ServerLevel level, BlockPos center) {
        int radius = 48;
        int minX = (center.getX() - radius) >> 4, maxX = (center.getX() + radius) >> 4;
        int minZ = (center.getZ() - radius) >> 4, maxZ = (center.getZ() + radius) >> 4;
        for (int x = minX; x <= maxX; x++) for (int z = minZ; z <= maxZ; z++) {
            var chunk = level.getChunkSource().getChunkNow(x, z);
            if (chunk == null) return false;
            for (var be : chunk.getBlockEntities().values())
                if (be instanceof com.carnis.mod.block.entity.PulsingHeartBlockEntity
                        && be.getBlockPos().distSqr(center) <= (double) radius * radius) return false;
        }
        try {
            var data = com.carnis.mod.economy.HiveEconomyStore.openOrInitializeNewWorld(level);
            for (var b : data.knownBlocks())
                if ((b.kind() == com.carnis.mod.economy.HiveOwnership.BlockKind.FOCUS
                        || b.kind() == com.carnis.mod.economy.HiveOwnership.BlockKind.HEART)
                        && BlockPos.of(b.position()).distSqr(center) <= (double) radius * radius) return false;
            return true;
        } catch (java.io.IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=seed_area_unavailable pos={} reason={}", center, failure.toString());
            return false;
        }
    }

    private static boolean containsTendril(ServerLevel level, ChunkPos chunk) {
        AABB bounds = new AABB(chunk.getMinBlockX(), level.getMinBuildHeight(), chunk.getMinBlockZ(),
                chunk.getMinBlockX() + 16, level.getMaxBuildHeight(), chunk.getMinBlockZ() + 16);
        return !level.getEntitiesOfClass(ParasiticTendrilEntity.class, bounds, Entity::isAlive).isEmpty();
    }
}
