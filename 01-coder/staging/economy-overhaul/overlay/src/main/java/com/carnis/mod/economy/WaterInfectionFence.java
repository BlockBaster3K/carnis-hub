package com.carnis.mod.economy;

import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;

/** The water wave has no way to transfer economic identity to water or sludge. */
public final class WaterInfectionFence {
    private WaterInfectionFence() { }
    public record Source(BlockPos pos, BlockState state, Object entity) { }
    public static Source capture(ServerLevel level, BlockPos pos) {
        if (level == null || pos == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)) return null;
        BlockState state = level.getBlockState(pos); Object entity = level.getBlockEntity(pos);
        Source source = new Source(pos.immutable(), state, entity);
        return valid(level, source) ? source : null;
    }
    public static boolean valid(ServerLevel level, Source source) {
        if (level == null || source == null || !level.isInWorldBounds(source.pos()) || !level.hasChunkAt(source.pos())
                || !source.state().equals(level.getBlockState(source.pos())) || source.entity() == null
                || source.entity() != level.getBlockEntity(source.pos()) || !DestructionFence.allowed(level, source.pos())) return false;
        BlockState state = source.state();
        if (state.is(ModBlocks.FLESH_VEINS.get())) return VeinGrowthEconomy.legacyVeinAllowed(level, source.pos());
        if (!state.is(ModBlocks.LIVING_FLESH.get()) && !state.is(ModBlocks.OSSIFIED_FLESH.get())
                && !state.is(ModBlocks.FIREPROOF_FLESH.get())) return false;
        return source.entity() instanceof FleshTransitionBlockEntity flesh && !flesh.isRemoved()
                && flesh.economicIdentityValid() && flesh.economicHiveId() == null;
    }
    public static boolean target(ServerLevel level, Source source, BlockPos pos) {
        return valid(level, source) && DestructionFence.allowed(level, pos);
    }
}
