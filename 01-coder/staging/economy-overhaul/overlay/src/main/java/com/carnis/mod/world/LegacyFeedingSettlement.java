package com.carnis.mod.world;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;

/** No migration in new worlds. Unowned/unproven remains cannot fund legacy growth or gestation. */
public final class LegacyFeedingSettlement {
    private LegacyFeedingSettlement() { }
    public static boolean removeRemains(ServerLevel level, Mob mob, BlockPos pos) {
        return false; // Identity and prey receipts cannot be proven on this path.
    }
}
