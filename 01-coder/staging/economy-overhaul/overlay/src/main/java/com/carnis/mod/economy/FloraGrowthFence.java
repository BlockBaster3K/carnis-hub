package com.carnis.mod.economy;

import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;

/** Temporary fence: natural flora has no physical economic provenance yet. */
public final class FloraGrowthFence {
    private FloraGrowthFence() { }
    public static boolean legacyAllowed(ServerLevel level, BlockPos flesh, BlockPos target) {
        if (level == null || flesh == null || target == null || !target.equals(flesh.offset(0, 1, 0))
                || !level.isInWorldBounds(flesh) || !level.hasChunkAt(flesh)
                || !level.getBlockState(flesh).is(ModBlocks.LIVING_FLESH.get())
                || !level.isInWorldBounds(target) || !level.hasChunkAt(target)
                || !level.getBlockState(target).isAir() || level.getBlockEntity(target) != null) return false;
        return SeedFleshEconomy.legacyFleshAllowed(level, flesh)
                && TissueBufferEconomy.legacyMutationAllowed(level, target);
    }
}
