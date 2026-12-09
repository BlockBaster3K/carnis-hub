package com.carnis.mod.economy;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;

/** Only a demonstrably unindexed loaded object may use selected legacy paths. */
public final class LegacyMemberFence {
    private LegacyMemberFence() { }
    public static boolean allowed(ServerLevel level, LivingEntity entity) {
        if (level == null || entity == null || entity.isRemoved() || entity.level() != level
                || level.getEntity(entity.getUUID()) != entity || TendrilInoculation.unresolved(entity)
                || entity.getPersistentData().getBoolean(ManualHiveBootstrap.PENDING)) return false;
        var id = HiveNodeIdentity.readEntity(entity.getPersistentData(), entity.getUUID());
        if (!id.isValid() || id.isBound()) return false;
        try {
            var data = HiveEconomyStore.attachIfInitialized(level);
            return data == null || !data.isWriteFailed() && data.entity(entity.getUUID()) == null
                    && !data.hasConsumedBulbBuilder(entity.getUUID());
        } catch (IOException | IllegalStateException failure) { return false; }
    }
}
