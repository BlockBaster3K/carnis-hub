package com.carnis.mod.world;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.CerebralNexusEntity;
import com.carnis.mod.entity.FleshbornEntity;
import com.carnis.mod.init.ModBlockTags;
import com.carnis.mod.init.ModEntities;
import com.carnis.mod.init.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

/**
 * Появление Плоторождённого (fleshborn) из желудочной купели.
 *
 * <p>Плоторождённый — обычная боевая единица Улья, поэтому он рождается
 * ИЗ ТОГО ЖЕ механизма, что и Амальгама плоти (купель, переварившая
 * желудочным соком), но несоизмеримо чаще: каждое переваривание жертвы
 * с шансом {@value #SPAWN_CHANCE} изрыгает Плоторождённого.
 *
 * <p>Ограничения (ТЗ, разделы 2–3):
 * <ul>
 *   <li>фаза заражения ≥ 2, что в коде означает: рядом (≤32 блоков) живой
 *       Разумный нерв — либо купель стоит в чанке, где ≥40% проверенных
 *       блоков — блоки Улья ({@link ModBlockTags#HIVE_BLOCKS});</li>
 *   <li>популяционный потолок: не более {@value #MAX_FLESHBORN_NEARBY} живых
 *       Плоторождённых в радиусе {@value #NEARBY_RADIUS} блоков от купели;</li>
 *   <li>сама жертва не обязательна: механизм срабатывает на любом переваривании
 *       в купели (так же рождается Амальгама).</li>
 * </ul>
 *
 * <p>Рождение: Плоторождённый выбрасывается вверх (deltaMovement.y = 0.35),
 * над центром купели, с «кипящими» частицами — тот же физиономичный
 * выброс, что и у Амальгамы.
 */
public final class FleshbornBirths {

    /** Шанс рождения Плоторождённого за один DigestedEvent купели (обычный юнит = часто). */
    public static final float SPAWN_CHANCE = 0.93F;

    /** Популяционный потолок в округе купели. */
    public static final int MAX_FLESHBORN_NEARBY = 6;

    /** Радиус учёта существующих Плоторождённых. */
    public static final double NEARBY_RADIUS = 24.0D;

    /** Радиус поиска живого Разумного нерва как признака фазы заражения ≥ 2. */
    public static final double NEARBY_NEXUS_RADIUS = 32.0D;

    /** Шаг выборки плотности блоков Улья в чанке (каждый 4-й срез по Y). */
    public static final int PHASE_DENSITY_Y_STEP = 4;

    /** Доля блоков Улья в чанке, считаемая признаком фазы заражения ≥ 2. */
    public static final double PHASE_DENSITY_FRACTION = 0.40D;

    private FleshbornBirths() {
    }

    /**
     * Вызывается купелем при каждом переваривании (и «чужой» жертвы, и
     * заражённой жертвы Улья). Решение о рождении принимается здесь.
     */
    public static void onBasinDigestion(ServerLevel server, BlockPos basin) {
        if (server.random.nextFloat() >= SPAWN_CHANCE) {
            return;
        }
        AABB area = new AABB(basin).inflate(NEARBY_RADIUS);
        long nearby = server.getEntitiesOfClass(FleshbornEntity.class, area, Entity::isAlive).size();
        if (nearby >= MAX_FLESHBORN_NEARBY) {
            // Популяционный потолок: купель переполнена, новых Плоторождённых не изрыгает.
            return;
        }
        if (!isInfectionPhaseAtLeastTwo(server, basin)) {
            return;
        }
        FleshbornEntity fleshborn = ModEntities.FLESHBORN.get().create(server);
        if (fleshborn == null) return;
        fleshborn.moveTo(basin.getX() + 0.5D, basin.getY() + 1.0D, basin.getZ() + 0.5D,
                server.random.nextFloat() * 360.0F, 0.0F);
        fleshborn.setDeltaMovement(0.0D, 0.35D, 0.0D);
        fleshborn.hasImpulse = true;
        var ticket = com.carnis.mod.economy.BasinEconomy.begin(server, basin,
                com.carnis.mod.economy.HiveSpendJournal.Action.BASIN_FLESHBORN, fleshborn);
        if (ticket == null || !com.carnis.mod.economy.BasinEconomy.spawn(server, ticket, fleshborn)) return;

        // «Закипевшая» поверхность купели в момент выброса.
        server.sendParticles(ParticleTypes.BUBBLE_COLUMN_UP,
                basin.getX() + 0.5D, basin.getY() + 0.8D, basin.getZ() + 0.5D,
                18, 0.45D, 0.1D, 0.45D, 0.03D);
        server.sendParticles(ParticleTypes.CRIMSON_SPORE,
                basin.getX() + 0.5D, basin.getY() + 1.0D, basin.getZ() + 0.5D,
                10, 0.5D, 0.3D, 0.5D, 0.02D);
        server.playSound(null, basin, ModSounds.HIVE_SPAWN_ALERT.get(),
                SoundSource.HOSTILE, 0.9F, 0.8F);
        CarnisMod.LOGGER.info("Желудочная купель в {} исторгла Плоторождённого (живых рядом: {})",
                basin, nearby + 1);
    }

    /**
     * Фаза заражения ≥ 2: рядом живой Разумный нерв, либо купель стоит в
     * плотно застроенном Ульём чанке (≥40% проверенных блоков — блоки Улья).
     * Выборка идёт по каждому 4-му срезу Y (полный проход по чанку избыточен).
     */
    static boolean isInfectionPhaseAtLeastTwo(ServerLevel server, BlockPos basin) {
        AABB near = new AABB(basin).inflate(NEARBY_NEXUS_RADIUS);
        boolean nexusNearby = !server.getEntitiesOfClass(CerebralNexusEntity.class, near, Entity::isAlive)
                .isEmpty();
        if (nexusNearby) {
            return true;
        }
        int minX = (basin.getX() >> 4) << 4;
        int minZ = (basin.getZ() >> 4) << 4;
        int minY = server.getMinBuildHeight();
        int maxY = server.getMaxBuildHeight();
        int sampled = 0;
        int hive = 0;
        for (int x = minX; x < minX + 16; x++) {
            for (int z = minZ; z < minZ + 16; z++) {
                for (int y = minY; y < maxY; y += PHASE_DENSITY_Y_STEP) {
                    BlockState state = server.getBlockState(new BlockPos(x, y, z));
                    sampled++;
                    if (state.is(ModBlockTags.HIVE_BLOCKS)) {
                        hive++;
                    }
                }
            }
        }
        return sampled > 0 && (double) hive >= (double) sampled * PHASE_DENSITY_FRACTION;
    }
}
