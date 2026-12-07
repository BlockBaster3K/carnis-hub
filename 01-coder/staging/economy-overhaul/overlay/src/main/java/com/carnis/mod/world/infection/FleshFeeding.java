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
 * точек в окне 5×3×5 вокруг себя и обращает до 3–5 пригодных блоков:
 * <ul>
 *   <li><b>дёрн</b> — {@code grass_block}/{@code mycelium} → {@code dirt}, Улей получает <b>1 биомассы</b>;</li>
 *   <li><b>мелкая растительность</b> ({@link net.minecraft.world.level.block.BushBlock}:
 *       травы, цветы, папоротники, саженцы, грибы, кусты) → в воздух
 *       (подводная — в воду), Улей получает <b>2 биомассы</b>.</li>
 * </ul>
 * Подтверждённая привязанная плоть пополняет казну своего улья; непривязанная
 * продолжает пополнять общий legacy-фонд. Мир и казна не сохраняются атомарно.
 *
 * <p><b>Цена производительности:</b> никакого полного перебора объёма. На один
 * случайный тик плоти — один бросок 1/4 и до {@value #MAX_PROBES} разных
 * проб, с выбранным на этот проход лимитом от трёх до пяти блоков. Смертельно опасный для
 * травы в густой чаще, почти бесплатный в скале.
 */
public final class FleshFeeding {
    private static final int MAX_PROBES = 24;
    private static final int ATTEMPT_DIVISOR = 4;
    private static final DustParticleOptions DUST =
            new DustParticleOptions(new Vector3f(0.3F, 0.15F, 0.1F), 1.0F);

    private FleshFeeding() {
    }

    /** Окно поедания: ±2 по горизонтали, ±1 по вертикали вокруг клетки плоти. */
    public static void feedFromFlesh(ServerLevel level, BlockPos fleshPos, RandomSource random) {
        int strength = CarnisConfig.SERVER.growthSuppressionStrength.get();
        if (strength <= 0) return;
        if (random.nextInt(ATTEMPT_DIVISOR) != 0) return;
        // Preserve the existing heart rule, but don't scan the index on skipped attempts.
        if (!HiveNetwork.heartAlive(level)) return;
        // A stale random-tick state is not evidence that living flesh is still present.
        if (fleshPos == null || !level.isInWorldBounds(fleshPos) || !level.hasChunkAt(fleshPos)
                || !level.getBlockState(fleshPos).is(com.carnis.mod.init.ModBlocks.LIVING_FLESH.get())) return;
        var bound = com.carnis.mod.economy.FleshVegetationEconomy.capture(level, fleshPos);
        var source = bound == null ? com.carnis.mod.economy.WaterInfectionFence.capture(level, fleshPos) : null;
        if (bound == null && source == null || !level.getWorldBorder().isWithinBounds(fleshPos)) return;

        float consumeChance = strength / 100.0F;
        BlockState dirt = Blocks.DIRT.defaultBlockState();
        BlockState air = Blocks.AIR.defaultBlockState();
        BlockState water = Blocks.WATER.defaultBlockState();
        int converted = 0;
        int limit = 3 + random.nextInt(3);
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();

        // A coprime stride visits distinct cells of the 5×3×5 window without an allocation.
        int start = random.nextInt(75);
        int step;
        do { step = 1 + random.nextInt(74); } while (step % 3 == 0 || step % 5 == 0);
        for (int probe = 0; probe < MAX_PROBES && converted < limit; probe++) {
            if (!(bound != null ? com.carnis.mod.economy.FleshVegetationEconomy.valid(level, bound)
                    : com.carnis.mod.economy.WaterInfectionFence.valid(level, source))
                    || !level.getWorldBorder().isWithinBounds(fleshPos)) break;
            int cell = (start + probe * step) % 75;
            cursor.set(fleshPos.getX() + cell % 5 - 2,
                    fleshPos.getY() + cell / 25 - 1,
                    fleshPos.getZ() + cell / 5 % 5 - 2);
            if (!level.isInWorldBounds(cursor) || !level.hasChunkAt(cursor)
                    || !level.getWorldBorder().isWithinBounds(cursor)) continue;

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
            if (!HiveNetwork.heartAlive(level)) break;
            // This path has no proof for replacing block entities, indices or adjacent claims.
            long amount = turf ? 1L : 2L;
            if (state.hasBlockEntity() || level.getBlockEntity(target) != null
                    || !(bound != null ? com.carnis.mod.economy.FleshVegetationEconomy.target(level, bound, target)
                         : com.carnis.mod.economy.WaterInfectionFence.target(level, source, target))
                    || bound != null && !com.carnis.mod.economy.FleshVegetationEconomy.canCredit(level, bound, amount)
                    || !level.getBlockState(target).equals(state)) continue;
            if (bound != null && !com.carnis.mod.economy.FleshVegetationEconomy.tryEnter(level, target)) continue;
            try {
                if (bound != null && !com.carnis.mod.economy.FleshVegetationEconomy.takeBudget(level, bound.hive())) break;
                try {
                    if (!level.setBlockAndUpdate(target, replacement)) {
                        com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=flesh_feeding_uncertain pos={} reason=set_rejected world_save_atomic=false",target);
                        break;
                    }
                } catch (RuntimeException failure) {
                    com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=flesh_feeding_uncertain pos={} reason={} world_save_atomic=false",target,failure.toString());
                    break;
                }
                // setBlock may invoke arbitrary callbacks: an uncertain mutation is never credited.
                if (!HiveNetwork.heartAlive(level) || !level.getWorldBorder().isWithinBounds(fleshPos) || !level.getWorldBorder().isWithinBounds(target)
                        || !(bound != null ? com.carnis.mod.economy.FleshVegetationEconomy.target(level, bound, target)
                             : com.carnis.mod.economy.WaterInfectionFence.target(level, source, target))
                        || !level.getBlockState(target).equals(replacement) || level.getBlockEntity(target) != null) {
                    com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=flesh_feeding_uncertain pos={} reason=post_set_changed world_save_atomic=false",target);
                    break;
                }
                if (bound != null) {
                    if (!com.carnis.mod.economy.FleshVegetationEconomy.credit(level, bound, target, amount)) {
                        com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=vegetation_feeding_uncertain hive={} target={} reason=credit_failed world_save_atomic=false", bound.hive(), target);
                        break;
                    }
                } else {
                    CarnisWorldData.get(level).addBiomassPoints(turf ? 1L : 2L);
                    com.carnis.mod.network.ModMessages.sendToPlayersInLevel(level);
                }
            } finally {
                if (bound != null) com.carnis.mod.economy.FleshVegetationEconomy.leave(level, target);
            }
            converted++;
            level.sendParticles(DUST, target.getX() + 0.5D, target.getY() + 1.0D, target.getZ() + 0.5D,
                    3, 1.0D, 0.3D, 1.0D, 0.0D);
            level.playSound(null, target,
                    turf ? SoundEvents.GRASS_BREAK : SoundEvents.ITEM_BREAK,
                    SoundSource.BLOCKS, 0.25F, 1.0F);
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
