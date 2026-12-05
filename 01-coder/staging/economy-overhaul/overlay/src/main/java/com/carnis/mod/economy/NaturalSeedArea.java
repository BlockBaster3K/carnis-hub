package com.carnis.mod.economy;

import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import java.io.IOException;
import java.util.UUID;

/** Verify a new natural focus at inoculation as well as at custom-group spawn.
 * Never force-load chunks or infer an owner from proximity. */
public final class NaturalSeedArea {
    private static final int RADIUS = 48;
    private NaturalSeedArea() { }
    private static boolean near(BlockPos a, BlockPos b) {
        double x = (double)a.getX()-b.getX(), y = (double)a.getY()-b.getY(), z = (double)a.getZ()-b.getZ();
        return x*x+y*y+z*z <= (double)RADIUS*RADIUS;
    }
    public static String check(ServerLevel level, BlockPos center, HiveEconomyData data, UUID source) {
        // A second member of the same group reuses its existing source, without another grant.
        if (source != null && data.starter(source) != null) return "ok";
        int minX = (center.getX()-RADIUS)>>4, maxX = (center.getX()+RADIUS)>>4;
        int minZ = (center.getZ()-RADIUS)>>4, maxZ = (center.getZ()+RADIUS)>>4;
        for (int x=minX; x<=maxX; x++) for (int z=minZ; z<=maxZ; z++) {
            var chunk = level.getChunkSource().getChunkNow(x,z);
            if (chunk == null) return "unloaded_chunk";
            for (var be : chunk.getBlockEntities().values())
                if (be instanceof PulsingHeartBlockEntity heart && near(heart.getBlockPos(), center)) return "near_heart";
        }
        for (var block : data.knownBlocks())
            if ((block.kind() == HiveOwnership.BlockKind.FOCUS || block.kind() == HiveOwnership.BlockKind.HEART)
                    && near(BlockPos.of(block.position()), center)) return "near_indexed_focus_or_heart";
        return "ok";
    }
    public static String check(ServerLevel level, BlockPos center, UUID source) {
        try {
            return check(level, center, HiveEconomyStore.openOrInitializeNewWorld(level), source);
        } catch (IOException | IllegalStateException failure) {
            return "store_unavailable";
        }
    }
}
