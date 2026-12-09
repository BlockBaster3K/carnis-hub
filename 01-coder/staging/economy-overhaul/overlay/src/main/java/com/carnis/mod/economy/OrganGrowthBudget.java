package com.carnis.mod.economy;

import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import java.util.UUID;

/** A non-persistent scheduling floor, not an economic hold. Every spend is revalidated. */
public final class OrganGrowthBudget {
    private OrganGrowthBudget() { }
    public static boolean allows(ServerLevel level, HiveEconomyData data, UUID hive, long cost) {
        if (level == null || data == null || hive == null || cost < 0 || data.isWriteFailed() || !data.hasHive(hive)) return false;
        long available=data.available(hive), reserve=data.reserve(hive), needed=0;
        for (long position : data.heartPositions(hive)) {
            BlockPos pos=BlockPos.of(position);
            if (!level.hasChunkAt(pos) || !(level.getBlockEntity(pos) instanceof PulsingHeartBlockEntity heart)
                    || HiveGameDiagnostics.heart(level,pos,data).status()!=HiveGameDiagnostics.Status.MATCH) continue;
            needed=Math.max(needed,heart.organGrowthSavings(level,data));
        }
        // Subtraction avoids overflow and allows partial savings to accumulate.
        return available >= reserve && available - reserve >= needed && available - reserve - needed >= cost;
    }
}
