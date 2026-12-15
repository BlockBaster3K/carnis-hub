package com.carnis.mod.world;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.core.BlockPos;
public final class HiveNetwork {
    private final ServerLevel level; private HiveNetwork(ServerLevel level){this.level=level;}
    public enum Kind { INFECTION, HEART, VEIN_SOIL_ANCHOR }
    public boolean anyWithin(Kind k, BlockPos p,int radius){return level.testHeart!=null;}
    public int liveFleshAnchor(ServerLevel l, BlockPos p,int radius){
        if (!l.testChunkLoaded) return -1;
        for (var entry : l.testStates.entrySet()) {
            var state=entry.getValue(); var pos=entry.getKey();
            if (pos.distSqr(p)<=radius*radius && (state.is(com.carnis.mod.init.ModBlocks.VEINED_SOIL.get())
                    || com.carnis.mod.block.HiveBody.isFlesh(state)) && state.isSolidRender(l,pos)) return 1;
        }
        return 0;
    }
    public static void observe(ServerLevel l,BlockPos p,net.minecraft.world.level.block.state.BlockState s,boolean present){}
    public static HiveNetwork get(ServerLevel level){return new HiveNetwork(level);}
    public java.util.List<BlockPos> positions(Kind kind, BlockPos p, int radius){
        java.util.List<BlockPos> out=new java.util.ArrayList<>();
        for (BlockPos pos:level.testInfectionPositions) if (pos.distSqr(p)<=(double)radius*radius) out.add(pos);
        return out;
    }
    public static boolean heartAlive(ServerLevel level){return level.testHeart != null;}
    public static boolean shielded(ServerLevel level, BlockPos p) { return false; }
    public static PulsingHeartBlockEntity nearestHeart(ServerLevel level, BlockPos p, int radius) { return level.testHeart; }
}
