package com.carnis.mod.world.feature;

import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.WorldGenLevel;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;

/**
 * Покров плоти Зачахших пещер (carnis:festered_caves): любой естественный
 * камень, прикасающийся к открытому воздуху пещеры, покрывается живой или
 * окостеневшей плотью — «слаборазвитый организм» обречённо покрывает всё,
 * до чего достаёт. Охватывает весь чанк (стены, потолки, пол), руды и
 * неприродные блоки не трогает; вода и лава не трогаются (только соседство
 * с чистым воздухом считается «открытой поверхностью»).
 *
 * Фича идёт по всем чанкам биома без редкости: покров — определяющая
 * черта биома, а не украшение.
 */
public final class FleshVeneerFeature extends Feature<NoneFeatureConfiguration> {
    private static final int MIN_Y = -58;
    private static final int MAX_Y = 40;
    private static final double CONVERT_CHANCE = 0.80D;
    private static final int OSSIFIED_ROLL = 5; // каждый пятый — окостеневшая плоть
    private static final int MAX_VEINS = 48;
    private static final int VEIN_ATTEMPTS = 384;

    public FleshVeneerFeature() { super(NoneFeatureConfiguration.CODEC); }

    @Override
    public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> context) {
        WorldGenLevel level = context.level();
        RandomSource random = context.random();
        BlockPos origin = context.origin();
        int minX = origin.getX() & ~15;
        int minZ = origin.getZ() & ~15;
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        int converted = 0;
        for (int x = minX; x < minX + 16; x++) {
            for (int z = minZ; z < minZ + 16; z++) {
                for (int y = MIN_Y; y <= MAX_Y; y++) {
                    cursor.set(x, y, z);
                    BlockState state = level.getBlockState(cursor);
                    if (!OrganicFeatureUtil.naturalStone(state)) continue;
                    if (!touchesAir(level, cursor)) continue;
                    if (random.nextDouble() >= CONVERT_CHANCE) continue;
                    BlockState flesh = random.nextInt(OSSIFIED_ROLL) == 0
                            ? ModBlocks.OSSIFIED_FLESH.get().defaultBlockState()
                            : ModBlocks.LIVING_FLESH.get().defaultBlockState();
                    if (level.setBlock(cursor, flesh, 2)) converted++;
                }
            }
        }
        if (converted < 4) return false; // чанк без пещер: не тратить время на прожилки
        int veins = 0, attempts = 0;
        while (veins < MAX_VEINS && attempts < VEIN_ATTEMPTS) {
            attempts++;
            BlockPos pos = new BlockPos(
                    minX + random.nextInt(16),
                    MIN_Y + random.nextInt(MAX_Y - MIN_Y + 1),
                    minZ + random.nextInt(16));
            if (OrganicFeatureUtil.placeVein(level, origin, pos, MIN_Y, MAX_Y)) veins++;
        }
        return true;
    }

    private static boolean touchesAir(WorldGenLevel level, BlockPos.MutableBlockPos cursor) {
        for (Direction direction : Direction.values()) {
            cursor.move(direction);
            boolean air = level.getBlockState(cursor).isAir();
            cursor.move(direction.getOpposite());
            if (air) return true;
        }
        return false;
    }
}
