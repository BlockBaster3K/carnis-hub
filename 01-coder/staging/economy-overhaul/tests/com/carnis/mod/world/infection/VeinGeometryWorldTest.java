package com.carnis.mod.world.infection;
import com.carnis.mod.economy.*;
import com.carnis.mod.block.FleshVeinsBlock;
import com.carnis.mod.block.entity.FleshVeinsBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.*;
import java.util.*;
public class VeinGeometryWorldTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static void ground(ServerLevel l,BlockPos p){var s=new BlockState();s.type=new Object();s.solid=true;l.testStates.put(p,s);}
 static void flesh(ServerLevel l,Mob mob,BlockPos p){ground(l,p);check(SeedFleshEconomy.seed(l,mob,p,l.getBlockState(p)),"flesh seeded "+p);}
 static void vein(ServerLevel l,BlockPos source,BlockPos p){ground(l,p.below());var s=ModBlocks.FLESH_VEINS.get().defaultBlockState();s.testFace=Direction.DOWN;check(VeinGrowthEconomy.grow(l,source,p,Direction.DOWN,s,()->true),"vein "+p);}
 static int tier(ServerLevel l,BlockPos p){return FleshVeinsBlock.tierOf(l.getBlockState(p));}
 public static void main(String[] args)throws Exception {
  Path dir=Files.createTempDirectory("geometry-world-");try {
   var l=new ServerLevel(new MinecraftServer(dir),"geometry");var mob=new Mob();var id=UUID.randomUUID();
   check(HiveFocusGame.infect(l,id,mob,new BlockPos(-20,64,0)),"focus");
   var f=new ArrayList<BlockPos>();var v=new ArrayList<BlockPos>();
   for(int x=0;x<4;x++){var fp=new BlockPos(x,64,0);flesh(l,mob,fp);f.add(fp);}
   for(int x=0;x<4;x++){var vp=new BlockPos(x,64,1);vein(l,f.get(x),vp);v.add(vp);}
   for(var p:v){check(VeinGeometryWorld.update(l,p),"complete local world");check(tier(l,p)==1,"veins parallel to flesh are T1");}
   var outward=new BlockPos(1,64,2);vein(l,v.get(1),outward);
   var parent=(FleshVeinsBlockEntity)l.getBlockEntity(v.get(1));
   check(VeinPendingPulses.get(l).childCount(v.get(1),parent.identity())==1 && VeinTierEngine.canGrow(l,v.get(1)),"one child leaves room for a bounded branch");
   check(!VeinGeometryWorld.update(l,v.get(1)) && tier(l,v.get(1))==2 && VeinGeometryWorld.update(l,v.get(1)),"outward neighbour raises near-flesh tier");
   var added=new BlockPos(1,64,3);flesh(l,mob,added);
   check(!VeinGeometryWorld.update(l,v.get(1)) && tier(l,v.get(1))==1 && VeinGeometryWorld.update(l,v.get(1)),"closer flesh lowers tier");
   var second=new BlockPos(2,64,2);vein(l,v.get(1),second);
   var pulses=VeinPendingPulses.get(l);check(pulses.childCount(v.get(1),parent.identity())==2 && !VeinTierEngine.canGrow(l,v.get(1)),"branch count bounded at two");
   var saved=VeinPendingPulses.load(pulses.save(new net.minecraft.nbt.CompoundTag()));check(saved.childCount(v.get(1),parent.identity())==2,"branch index survives reload");
   VeinTierEngine.onVeinRemoved(l,second,l.getBlockState(second));l.removeBlock(second,false);
   check(pulses.childCount(v.get(1),parent.identity())==1 && VeinTierEngine.canGrow(l,v.get(1)),"cut releases branch slot");
   l.testUnloaded.add(v.get(1).offset(3,0,0));
   check(!VeinGeometryWorld.update(l,v.get(1)) && tier(l,v.get(1))==1,"unknown loaded boundary is not guessed");l.testUnloaded.clear();

   var j=new ServerLevel(new MinecraftServer(dir),"jam");var jm=new Mob();check(HiveFocusGame.infect(j,UUID.randomUUID(),jm,new BlockPos(0,64,0)),"jam focus");
   var center=new BlockPos(3,64,0);var east=center.offset(1,0,0);var west=center.offset(-1,0,0);var north=center.offset(0,0,-1);
   flesh(j,jm,east);flesh(j,jm,west);flesh(j,jm,north);vein(j,east,center);
   var other=center.offset(0,0,1);vein(j,east,other);ground(j,center.above());
   check(!VeinGeometryWorld.update(j,center) && tier(j,center)==3 && VeinGeometryWorld.update(j,center),"three flesh neighbours cause T3");
   j.testTime=599;check(VeinGeometryWorld.update(j,center) && tier(j,center)==3,"jam does not mature early");
   j.testTime=600;check(!VeinGeometryWorld.update(j,center) && tier(j,center)==4 && VeinGeometryWorld.update(j,center),"stable jam matures to T4");
   check(((FleshVeinsBlockEntity)j.getBlockEntity(center)).absorptionPending(),"T4 requests absorption");
   var fourth=center.above();flesh(j,jm,fourth);j.testTime=601;
   check(VeinGeometryWorld.update(j,center) && tier(j,center)==4,"four adjacent flesh independently give T4");
   j.testStates.put(fourth,new BlockState());j.testTime=602;
   check(!VeinGeometryWorld.update(j,center) && tier(j,center)==3 && VeinGeometryWorld.update(j,center),"changed enclosure resets jam and drops tier");
   var k=new ServerLevel(new MinecraftServer(dir),"foreign");var own=new Mob();var foreign=new Mob();
   check(HiveFocusGame.infect(k,UUID.randomUUID(),own,new BlockPos(0,64,0)),"own focus");
   check(HiveFocusGame.infect(k,UUID.randomUUID(),foreign,new BlockPos(80,64,0)),"foreign focus");
   var kp=new BlockPos(10,64,0);var kf=kp.offset(1,0,0);flesh(k,own,kf);flesh(k,foreign,kp.offset(-1,0,0));vein(k,kf,kp);
   check(VeinGeometryWorld.update(k,kp) && tier(k,kp)==1,"foreign flesh cannot count as own enclosure");
   System.out.println("VeinGeometryWorldTest: PASS (actual geometry and ledger on simulated blocks/chunks)");
  } finally {try(var files=Files.walk(dir)){files.sorted(Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
