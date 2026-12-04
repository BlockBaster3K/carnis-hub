package com.carnis.mod.economy;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;

/** Legacy heart morphing cannot claim owned flesh or mutate through active claims. */
public final class LegacyHeartSiteFence {
    private LegacyHeartSiteFence() { }
    public static boolean allowed(ServerLevel level, BlockPos flesh) {
        if (level == null || flesh == null || !level.isInWorldBounds(flesh) || !level.hasChunkAt(flesh)
                || !level.getBlockState(flesh).is(com.carnis.mod.init.ModBlocks.LIVING_FLESH.get())) return false;
        BlockPos above=flesh.offset(0,1,0);
        return level.isInWorldBounds(above) && level.hasChunkAt(above)
                && level.getBlockState(above).isAir() && level.getBlockEntity(above) == null
                && SeedFleshEconomy.legacyFleshAllowed(level,flesh)
                && DestructionFence.allowed(level,flesh) && DestructionFence.allowed(level,above);
    }
}
