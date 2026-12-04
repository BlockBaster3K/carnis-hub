package com.carnis.mod.world;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.core.BlockPos;
public final class HiveNetwork {
    private final ServerLevel level; private HiveNetwork(ServerLevel level){this.level=level;}
    public enum Kind { INFECTION }
    public static HiveNetwork get(ServerLevel level){return new HiveNetwork(level);}
    public java.util.List<BlockPos> positions(Kind kind, BlockPos p, int radius){return new java.util.ArrayList<>(level.testInfectionPositions);}
    public static boolean heartAlive(ServerLevel level){return level.testHeart != null;}
    public static boolean shielded(ServerLevel level, BlockPos p) { return false; }
    public static PulsingHeartBlockEntity nearestHeart(ServerLevel level, BlockPos p, int radius) { return level.testHeart; }
}
