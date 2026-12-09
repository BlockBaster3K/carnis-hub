package com.carnis.mod.economy;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;

/** Search only hearts whose infected-member origin was explicitly recorded; never loads chunks. */
public final class NaturalHeartLocator {
    public record Result(BlockPos position, boolean loaded) { }
    private NaturalHeartLocator() { }
    public static Result nearest(ServerLevel level, BlockPos origin, HiveEconomyData data) {
        if (data.isWriteFailed()) return null;
        Result best = null; double distance = Double.POSITIVE_INFINITY;
        for (var entry : data.starterEntries()) {
            if (data.hasPendingPromotion(entry.plan().hive())) continue;
            for (var heart : entry.hearts()) {
            var binding = data.block(heart.position());
            if (binding == null || binding.kind() != HiveOwnership.BlockKind.HEART
                    || !binding.hive().equals(entry.plan().hive()) || !binding.instance().equals(heart.instance())) continue;
            BlockPos pos = BlockPos.of(heart.position());
            if (!level.isInWorldBounds(pos)) continue;
            boolean loaded = level.hasChunkAt(pos);
            if (loaded && HiveGameDiagnostics.heart(level, pos, data).status() != HiveGameDiagnostics.Status.MATCH) continue;
            double dx = (double) pos.getX() - origin.getX(), dy = (double) pos.getY() - origin.getY(), dz = (double) pos.getZ() - origin.getZ();
            double d = dx*dx + dy*dy + dz*dz;
            if (d < distance) { distance = d; best = new Result(pos, loaded); }
            }
        }
        return best;
    }
}
