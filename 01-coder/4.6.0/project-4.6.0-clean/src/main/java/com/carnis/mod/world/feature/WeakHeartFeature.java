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

import java.util.ArrayList;
import java.util.List;

/**
 * «Одно сердце» Зачахших пещер: слаборазвитый организм не строит гнёзд,
 * а выращивает единственное сердце на плоте из живой плоти. Сердце спящее:
 * будит его только заражение, которое разрастается по покрову биома.
 *
 * Редкость — через placed_feature (раз в ~48 чанков), чтобы подземелья
 * не перенасыщались сердцами.
 */
public final class WeakHeartFeature extends Feature<NoneFeatureConfiguration> {
    private static final int MIN_Y = -58;
    private static final int MAX_Y = -10;
    private static final int SEARCH = 6;

    public WeakHeartFeature() { super(NoneFeatureConfiguration.CODEC); }

    @Override
    public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> context) {
        WorldGenLevel level = context.level();
        RandomSource random = context.random();
        // Орган (слабое сердце): таблицу конверсии не применяем; плоть — по адаптации по directive 2026-12-01.
        com.carnis.mod.world.CarnisWorldData adaptationData = level instanceof net.minecraft.server.level.ServerLevel serverLevel
                ? com.carnis.mod.world.CarnisWorldData.get(serverLevel) : null;
        BlockPos origin = context.origin();
        if (origin.getY() < MIN_Y - SEARCH || origin.getY() > MAX_Y + SEARCH) return false;
        List<BlockPos> sites = new ArrayList<>();
        for (int dy = -SEARCH; dy <= SEARCH; dy++) {
            BlockPos pos = origin.offset(0, dy, 0);
            if (!OrganicFeatureUtil.safeHeight(level, pos, MIN_Y - 8, MAX_Y + 8)) continue;
            if (!level.getBlockState(pos).isAir() || !level.getBlockState(pos.above()).isAir()) continue;
            BlockPos floorPos = pos.below();
            BlockState floor = level.getBlockState(floorPos);
            if (!OrganicFeatureUtil.naturalStone(floor) && !floor.is(ModBlocks.LIVING_FLESH.get())
                    && !floor.is(ModBlocks.OSSIFIED_FLESH.get())) continue;
            if (!floor.isFaceSturdy(level, floorPos, Direction.UP)) continue;
            sites.add(pos.immutable());
        }
        if (sites.isEmpty()) return false;
        BlockPos heartPos = sites.get(random.nextInt(sites.size()));
        for (int dx = -1; dx <= 1; dx++) {
            for (int dz = -1; dz <= 1; dz++) {
                BlockPos pad = heartPos.below().offset(dx, 0, dz);
                BlockState state = level.getBlockState(pad);
                if (!OrganicFeatureUtil.naturalStone(state) && !state.is(ModBlocks.LIVING_FLESH.get())
                        && !state.is(ModBlocks.OSSIFIED_FLESH.get())) continue;
                BlockState flesh = com.carnis.mod.world.infection.InfestationMappings.fleshFor(adaptationData);
                level.setBlock(pad, flesh, 2);
            }
        }
        if (!level.setBlock(heartPos, ModBlocks.PULSING_HEART.get().defaultBlockState(), 2)) return false;
        // Прожилки на углах плоти — соседство со стенкой пещеры, а не с сердцем.
        int veins = 0;
        for (int dx = -1; dx <= 1 && veins < 2; dx += 2) {
            for (int dz = -1; dz <= 1 && veins < 2; dz += 2) {
                BlockPos veinPos = heartPos.below().offset(dx, 1, dz);
                if (OrganicFeatureUtil.placeVein(level, origin, veinPos, MIN_Y - 8, MAX_Y + 8)) veins++;
            }
        }
        return true;
    }
}
