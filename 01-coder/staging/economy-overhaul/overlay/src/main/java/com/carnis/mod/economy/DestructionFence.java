package com.carnis.mod.economy;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import java.io.IOException;

/** Protect unresolved economic operations from these mod-owned destruction paths. */
public final class DestructionFence {
    private DestructionFence() { }
    public static boolean allowed(ServerLevel level, BlockPos pos) {
        if (level == null || pos == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)) return false;
        try {
            var data = HiveEconomyStore.attachIfInitialized(level);
            if (data == null) return true; // A genuinely uninitialized legacy world.
            if (data.isWriteFailed() || data.block(pos.asLong()) != null || claimed(data, pos)) return false;
            // A replacement can synchronously update adjacent blocks (including attached veins).
            // Check the journal by coordinate without reading or loading adjacent chunks.
            for (Direction direction : Direction.values()) {
                BlockPos adjacent = pos.relative(direction);
                if (level.isInWorldBounds(adjacent) && claimed(data, adjacent)) return false;
            }
            return true;
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    /** For effects: registered organs are allowed, but unresolved claims at this cell are not. */
    public static boolean unclaimed(ServerLevel level, BlockPos pos) {
        if (level == null || pos == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)) return false;
        try {
            var data=HiveEconomyStore.attachIfInitialized(level);
            return data == null || !data.isWriteFailed() && !claimed(data,pos);
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    private static boolean claimed(HiveEconomyData data, BlockPos pos) {
        return data.claimsSpendPosition(pos.asLong()) || data.claimsPromotionPosition(pos.asLong());
    }
}
