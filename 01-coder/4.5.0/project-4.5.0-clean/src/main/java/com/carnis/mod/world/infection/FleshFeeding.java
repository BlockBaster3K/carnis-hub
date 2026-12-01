package com.carnis.mod.world.infection;

import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.world.CarnisWorldData;
import com.carnis.mod.world.HiveNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import org.joml.Vector3f;

/**
 * Пожирание растительности самой плотью (решение заказчика 2026-11-29).
 *
 * <p>Раньше дёрн/растительность пожиралась только в сфере вокруг якоря Улья
 * (см. удалённый проход {@code HiveGrowthSuppressionEvents#onServerTickGrassWither}).
 * Теперь каждая клетка живой плоти — локальный «центр пожирания»: на своём
 * случайном тике, с небольшой вероятностью, она пробует несколько случайных
 * точек в окне 5×3×5 вокруг себя и обращает до двух пригодных блоков:
 * <ul>
 *   <li><b>дёрн</b> — {@code grass_block}/{@code mycelium} → {@code dirt}, Улей получает <b>1 биомассы</b>;</li>
 *   <li><b>мелкая растительность</b> ({@link net.minecraft.world.level.block.BushBlock}:
 *       травы, цветы, папоротники, саженцы, грибы, кусты) → в воздух
 *       (подводная — в воду), Улей получает <b>2 биомассы</b>.</li>
 * </ul>
 * Биомасса идёт в общий фонд {@link CarnisWorldData#addBiomassPoints} — сердце
 * «забирает» её оттуда же, куда и раньше, то есть фактически каждая плоть
 * передаёт добычу сердцу.
 *
 * <p><b>Цена производительности:</b> никакого полного перебора объёма. На один
 * случайный тик плоти — один бросок 1/8 и до {@value #MAX_PROBES} случайных
 * проб, максимум {@value #MAX_CONVERSIONS} обращения. Смертельно опасный для
 * травы в густой чаще, почти бесплатный в скале.
 */
public final class FleshFeeding {
    private static final int MAX_PROBES = 6;
    private static final int MAX_CONVERSIONS = 2;
    private static final int ATTEMPT_DIVISOR = 8;
    private static final DustParticleOptions DUST =
            new DustParticleOptions(new Vector3f(0.3F, 0.15F, 0.1F), 1.0F);

    private FleshFeeding() {
    }

    /** Окно поедания: ±2 по горизонтали, ±1 по вертикали вокруг клетки плоти. */
    public static void feedFromFlesh(ServerLevel level, BlockPos fleshPos, RandomSource random) {
        int strength = CarnisConfig.SERVER.growthSuppressionStrength.get();
        if (strength <= 0) return;
        // Без живого якоря Улья плоть не тратит силы на пожирание (биомассу некому принять).
        if (!HiveNetwork.heartAlive(level)) return;
        if (random.nextInt(ATTEMPT_DIVISOR) != 0) return;

        float consumeChance = strength / 100.0F;
        BlockState dirt = Blocks.DIRT.defaultBlockState();
        BlockState air = Blocks.AIR.defaultBlockState();
        BlockState water = Blocks.WATER.defaultBlockState();
        int converted = 0;
        long biomass = 0L;
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();

        for (int probe = 0; probe < MAX_PROBES && converted < MAX_CONVERSIONS; probe++) {
            cursor.set(fleshPos.getX() + random.nextInt(5) - 2,
                    fleshPos.getY() + random.nextInt(3) - 1,
                    fleshPos.getZ() + random.nextInt(5) - 2);
            if (!level.isInWorldBounds(cursor) || !level.hasChunkAt(cursor)) continue;

            BlockState state = level.getBlockState(cursor);
            boolean turf = state.is(Blocks.GRASS_BLOCK) || state.is(Blocks.MYCELIUM);
            boolean plant = !turf && isEdiblePlant(state);
            if (!turf && !plant) continue;
            if (random.nextFloat() >= consumeChance) continue;

            BlockState replacement;
            if (turf) {
                replacement = dirt;
            } else if (state.getFluidState().is(net.minecraft.tags.FluidTags.WATER)) {
                replacement = water; // водоросль съедена, вода осталась
            } else {
                replacement = air;
            }

            BlockPos target = cursor.immutable();
            if (!level.setBlockAndUpdate(target, replacement)) continue;
            level.sendParticles(DUST, target.getX() + 0.5D, target.getY() + 1.0D, target.getZ() + 0.5D,
                    3, 1.0D, 0.3D, 1.0D, 0.0D);
            level.playSound(null, target,
                    turf ? SoundEvents.GRASS_BREAK : SoundEvents.ITEM_BREAK,
                    SoundSource.BLOCKS, 0.25F, 1.0F);
            biomass += turf ? 1L : 2L;
            converted++;
        }

        if (biomass > 0L) {
            CarnisWorldData.get(level).addBiomassPoints(biomass);
            com.carnis.mod.network.ModMessages.sendToPlayersInLevel(level);
        }
    }

    /** Мелкая растительность, которую плоть обращает целиком; блоки Улья исключены тегом. */
    private static boolean isEdiblePlant(BlockState state) {
        if (state.isAir() || state.is(com.carnis.mod.init.ModBlockTags.HIVE_BLOCKS)) {
            return false;
        }
        return state.getBlock() instanceof net.minecraft.world.level.block.BushBlock;
    }
}
