package com.carnis.mod.economy;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;

/** Conservative sentinel insertion: never delete a support block to make room. */
public final class HeartSentinelBirth {
    private HeartSentinelBirth() { }
    public static HeartBirthEconomy.Outcome attempt(ServerLevel level, BlockPos spawnPos, LivingEntity guard) {
        if (level == null || spawnPos == null || guard == null || !guard.isAlive() || guard.isRemoved()
                || !level.isInWorldBounds(spawnPos) || !level.hasChunkAt(spawnPos) || !level.noCollision(guard))
            return HeartBirthEconomy.Outcome.REJECTED;
        return level.addFreshEntity(guard) ? HeartBirthEconomy.Outcome.SPAWNED : HeartBirthEconomy.Outcome.REJECTED;
    }
}
