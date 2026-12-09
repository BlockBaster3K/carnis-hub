package com.carnis.mod.world.infection;

import com.carnis.mod.block.FleshVeinsBlock;
import com.carnis.mod.block.HiveBody;
import com.carnis.mod.block.entity.FleshVeinsBlockEntity;
import com.carnis.mod.economy.SeedFleshEconomy;
import com.carnis.mod.economy.TissueBufferEconomy;
import com.carnis.mod.economy.VeinGrowthEconomy;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Block;
import java.util.*;

/** Bounded loaded-only snapshot; never use a partial, foreign, or uncertain receipt. */
final class VeinGeometryWorld {
    private static final int MAX_NODES = 192, DEPTH = 3, ANCHOR_RADIUS = 4;
    private static boolean waitForSnapshot(ServerLevel level, BlockPos pos, FleshVeinsBlockEntity root, String reason) {
        long now=level.getGameTime(); root.observeJam(false,0,now);
        // Sample sporadically rather than logging every random tick of every vein.
        if (Math.floorMod(now + (pos.asLong() & 1023L),1200L) < 12L)
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=vein_geometry_wait pos={} reason={}",pos,reason);
        return false;
    }
    private VeinGeometryWorld() { }
    private record Step(BlockPos pos, int depth) { }
    private static VeinGeometryPolicy.Pos point(BlockPos p) { return new VeinGeometryPolicy.Pos(p.getX(),p.getY(),p.getZ()); }
    static boolean update(ServerLevel level, BlockPos pos) {
        UUID hive = VeinGrowthEconomy.owner(level, pos);
        if (hive == null || !(level.getBlockEntity(pos) instanceof FleshVeinsBlockEntity root)) return false;
        Set<BlockPos> nodes = new HashSet<>(), examined = new HashSet<>();
        ArrayDeque<Step> queue = new ArrayDeque<>(); nodes.add(pos.immutable()); queue.add(new Step(pos.immutable(), 0));
        while (!queue.isEmpty()) {
            Step current=queue.remove(); if (current.depth()==DEPTH) continue;
            for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++) for(int z=-1;z<=1;z++) {
                if (x==0 && y==0 && z==0) continue;
                BlockPos p=current.pos().offset(x,y,z);
                if (level.isOutsideBuildHeight(p)) continue;
                if (!VeinMutationEngine.loaded(level,p)) return waitForSnapshot(level,pos,root,"unloaded");
                if (!examined.add(p) || !level.getBlockState(p).is(ModBlocks.FLESH_VEINS.get())) continue;
                if (!hive.equals(VeinGrowthEconomy.owner(level,p))) continue;
                if (nodes.add(p)) { if(nodes.size()>MAX_NODES) return waitForSnapshot(level,pos,root,"node_limit"); queue.add(new Step(p,current.depth()+1)); }
            }
        }
        Set<BlockPos> checked = new HashSet<>(); Set<VeinGeometryPolicy.Pos> flesh = new HashSet<>(), soil = new HashSet<>();
        for (BlockPos node:nodes) for(int x=-ANCHOR_RADIUS;x<=ANCHOR_RADIUS;x++)
            for(int y=-ANCHOR_RADIUS;y<=ANCHOR_RADIUS;y++) for(int z=-ANCHOR_RADIUS;z<=ANCHOR_RADIUS;z++) {
                if (Math.abs(x)+Math.abs(y)+Math.abs(z)>ANCHOR_RADIUS) continue;
                BlockPos p=node.offset(x,y,z); if(level.isOutsideBuildHeight(p) || !checked.add(p)) continue;
                if(!VeinMutationEngine.loaded(level,p)) return waitForSnapshot(level,pos,root,"unloaded");
                var state=level.getBlockState(p);
                if (HiveBody.isFlesh(state) && hive.equals(SeedFleshEconomy.owner(level,p))) flesh.add(point(p));
                else if (state.is(ModBlocks.VEINED_SOIL.get()) && hive.equals(TissueBufferEconomy.owner(level,p))) soil.add(point(p));
            }
        // Seeded soil is a temporary direction anchor only if no verified flesh is visible.
        Set<VeinGeometryPolicy.Pos> anchors = flesh.isEmpty() ? soil : flesh;
        if (anchors.isEmpty()) return waitForSnapshot(level,pos,root,"no_owned_anchor");
        int closeFlesh=0; boolean blocked=true; long signature=1;
        for(Direction face:Direction.values()) {
            BlockPos p=pos.relative(face); if(!VeinMutationEngine.loaded(level,p)) return false;
            var state=level.getBlockState(p); signature=31*signature+Block.getId(state);
            if (flesh.contains(point(p))) closeFlesh++;
            if (state.isAir() || state.canBeReplaced()) blocked=false;
        }
        boolean jammed=blocked && closeFlesh>=2;
        long progress=root.observeJam(jammed,signature,level.getGameTime());
        Set<VeinGeometryPolicy.Pos> points=new HashSet<>(); for(BlockPos p:nodes) points.add(point(p));
        var tiers=VeinGeometryPolicy.calculate(points,anchors,flesh,
                jammed?Set.of(point(pos)):Set.of(),jammed?Map.of(point(pos),progress):Map.of());
        Integer tier=tiers.get(point(pos)); if(tier==null) return false;
        var state=level.getBlockState(pos);
        if (!FleshVeinsBlock.isVein(state)) return false;
        int old=FleshVeinsBlock.tierOf(state);
        if (old != tier) {
            if(tier<4) root.setAbsorptionPending(false);
            if (!level.setBlock(pos,state.setValue(FleshVeinsBlock.TIER,tier),Block.UPDATE_ALL)
                    || level.getBlockEntity(pos) != root || !hive.equals(VeinGrowthEconomy.owner(level,pos))
                    || FleshVeinsBlock.tierOf(level.getBlockState(pos)) != tier) return false;
            if (tier==4) root.setAbsorptionPending(true);
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=vein_tier pos={} hive={} from={} to={} nearby_flesh={} jammed={} jam_ticks={}",pos,hive,old,tier,closeFlesh,jammed,progress);
            // Block updates may have synchronously changed neighbours. Re-snapshot on the next tick before absorption.
            return false;
        }
        if (tier==4) root.setAbsorptionPending(true);
        return true;
    }
}
