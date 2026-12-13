package com.carnis.mod.economy;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;
import java.util.UUID;

/** Conservative duplicate guard for a builder's indexed upgraded organs.
 * This only decides whether to search for a job; it grants no mutation rights.
 * The actual upgrade still validates the builder, target, costs and journal. */
public final class HiveUpgradePresence {
    private HiveUpgradePresence() { }

    public static boolean blocks(ServerLevel level, LivingEntity builder, Iterable<BlockPos> indexedPositions) {
        if (level == null || builder == null || indexedPositions == null) return true;
        UUID hive = HiveFocusGame.memberHive(level, builder);
        // Invalid, unbound or unavailable identity retains the old conservative rule.
        if (hive == null) return indexedPositions.iterator().hasNext();
        try {
            HiveEconomyData data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive)) return true;
            for (BlockPos pos : indexedPositions) {
                // An unloaded entry is unknown: do not load it or assume it is foreign.
                if (pos == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)) return true;
                long key = pos.asLong();
                // A conflicting action may be creating/removing an organ here.
                if (data.claimsSpendPosition(key) || data.claimsPromotionPosition(key)) return true;
                var binding = data.block(key);
                // Same-hive stale/conflicting entries remain conservative. A loaded,
                // unregistered or foreign entry cannot by itself suppress this hive.
                if (binding != null && hive.equals(binding.hive())) return true;
            }
            return false;
        } catch (IOException | IllegalStateException failure) {
            return true;
        }
    }
}
