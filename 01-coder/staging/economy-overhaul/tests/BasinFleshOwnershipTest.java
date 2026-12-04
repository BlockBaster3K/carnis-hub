import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;

public final class BasinFleshOwnershipTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static class Env {
  final ServerLevel l; final Mob builder=new Mob(), foreign=new Mob(); final HiveEconomyData data; final UUID hive, other;
  final BlockPos pos=new BlockPos(-30,64,-40); final int radius; final boolean large;
  Env(MinecraftServer server,String dim,boolean large)throws Exception{
   l=new ServerLevel(server,dim);this.large=large;radius=large?2:1;l.testBasinRadius=radius;
   var a=UUID.randomUUID();var b=UUID.randomUUID();
   check(HiveFocusGame.infect(l,a,builder,new BlockPos(0,64,0))&&HiveFocusGame.infect(l,b,foreign,new BlockPos(100,64,0)),"hives");
   data=HiveEconomyStore.attachExisting(l);hive=data.starter(a).plan().hive();other=data.starter(b).plan().hive();
   check(data.credit(hive,2000)&&data.credit(other,2000),"fund");BasinBuildEconomyTest.flesh(l,pos,radius);
  }
  BlockPos cell(int x,int z){return pos.offset(x,0,z);}
  FleshTransitionBlockEntity flesh(BlockPos p){return (FleshTransitionBlockEntity)l.getBlockEntity(p);}
  void legacy(BlockPos p){l.testStates.put(p,ModBlocks.LIVING_FLESH.get().defaultBlockState());l.testBlockEntities.put(p,new FleshTransitionBlockEntity());}
  void seed(BlockPos p,Mob source){var old=new BlockState();old.type=new Object();l.testStates.put(p,old);l.testBlockEntities.remove(p);check(SeedFleshEconomy.seed(l,source,p,old),"seed");}
  void cloneFlesh(BlockPos p){var n=new FleshTransitionBlockEntity();n.loadForTest(flesh(p).saveForTest());l.testBlockEntities.put(p,n);}
  boolean may(){return BasinEconomy.mayBuildBasin(l,pos,builder,large);}
  BasinEconomy.BuildTicket begin(){return BasinEconomy.beginBasinBuild(l,pos,builder,large);}
  boolean start(BasinEconomy.BuildTicket t){return BasinEconomy.startBasinBuild(l,pos,builder,t);}
  boolean checkCell(BlockPos p,BasinEconomy.BuildTicket t){return BasinEconomy.canReplaceBasinCell(l,pos,p,t);}
 }
 public static void main(String[]args)throws Exception{
  var root=Files.createTempDirectory("basin-flesh-owner-");
  try{var server=new MinecraftServer(root);
   for(boolean large:new boolean[]{false,true}){
    var e=new Env(server,"all-"+large,large);check(e.may(),"legacy footprint eligible");
    for(int x=-e.radius;x<=e.radius;x++)for(int z=-e.radius;z<=e.radius;z++){
     var p=e.cell(x,z);e.seed(p,e.foreign);
     check(e.other.equals(SeedFleshEconomy.owner(e.l,p))&&!e.may()&&e.begin()==null,"foreign denied at "+x+","+z);
     e.seed(p,e.builder);check(e.hive.equals(SeedFleshEconomy.owner(e.l,p))&&e.may(),"own paid flesh eligible");
    }
    var t=e.begin();check(t!=null && e.start(t),"own footprint starts with own tx claim");
    for(int x=-e.radius;x<=e.radius;x++)for(int z=-e.radius;z<=e.radius;z++)check(e.checkCell(e.cell(x,z),t),"own each cell");
    check(!e.checkCell(e.cell(e.radius+1,0),t),"outside footprint");
    for(int x=-e.radius;x<=e.radius;x++)for(int z=-e.radius;z<=e.radius;z++){
     var p=e.cell(x,z);check(e.checkCell(p,t),"check before simulated replacement");
     e.l.testStates.put(p,ModBlocks.ACID_FLESH.get().defaultBlockState());e.l.testBlockEntities.remove(p);
    }
    check(BasinEconomy.bindBuiltBasin(e.l,e.pos,e.builder,t) && BasinEconomy.settleBasinBuild(e.l,e.pos,t,true,false),"simulated complete footprint committed");
    var bad=new Env(server,"bad-"+large,large);var p=bad.cell(-bad.radius,bad.radius);var partial=new CompoundTag();partial.putUUID("carnis:economy_hive",bad.hive);bad.flesh(p).loadForTest(partial);
    check(!bad.may() && bad.begin()==null,"partial/corrupt identity denied");bad.legacy(p);
    check(bad.flesh(p).bindEconomicIdentity(bad.hive,UUID.randomUUID()) && !bad.may(),"unproven identity denied");bad.legacy(p);
    var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),bad.other,HiveSpendJournal.Action.INFECT_BLOCK,p.asLong(),UUID.randomUUID());
    check(bad.data.beginSpend(claim)==HiveSpendJournal.Result.APPLIED && !bad.may(),"other claim denied");
    check(bad.data.settleSpend(claim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release claim");
    bad.l.testUnloaded.add(p);check(!bad.may(),"unloaded denied");bad.l.testUnloaded.clear();
    var before=new Env(server,"before-"+large,large);p=before.cell(0,0);t=before.begin();check(t!=null,"hold before swap");before.cloneFlesh(p);
    check(!before.start(t) && BasinEconomy.settleBasinBuild(before.l,before.pos,t,false,true) && before.data.held(before.hive)==0,"same NBT replacement before start refunded");
    var during=new Env(server,"during-"+large,large);p=during.cell(during.radius,during.radius);t=during.begin();check(t!=null&&during.start(t),"started");
    var first=during.cell(-during.radius,-during.radius);check(during.checkCell(first,t),"first safe");
    final BlockPos changed=p;during.l.testSetHook=()->during.cloneFlesh(changed);
    check(during.l.setBlockAndUpdate(first,ModBlocks.ACID_FLESH.get().defaultBlockState()),"first write triggers callback");during.l.testSetHook=null;
    check(!during.checkCell(p,t)&&!BasinEconomy.settleBasinBuild(during.l,during.pos,t,false,true)&&during.data.held(during.hive)==(large?100:50),"callback replacement blocks later cell, retains hold");
    var disk=HiveEconomyData.openExisting(root.resolve("during-"+large+"/data/carnis_hive_economy_v6.dat"));
    check(disk.held(during.hive)==(large?100:50)&&disk.claimsSpendPosition(p.asLong()),"uncertain hold durable");
    var nonflesh=new Env(server,"nonflesh-"+large,large);p=nonflesh.cell(0,0);nonflesh.l.testStates.put(p,new BlockState());nonflesh.l.testBlockEntities.remove(p);
    t=nonflesh.begin();check(t!=null && nonflesh.start(t) && nonflesh.checkCell(p,t),"nonflesh allowed");nonflesh.legacy(p);
    check(!nonflesh.checkCell(p,t),"new living flesh cannot bypass snapshot");
    var quarantine=new Env(server,"write-"+large,large);NbtIo.failWrites=true;
    try{check(quarantine.begin()==null && quarantine.data.isWriteFailed(),"write failure quarantines before world changes");}finally{NbtIo.failWrites=false;}
    check(quarantine.l.testSetCalls==0,"no placement on failed hold");
   }
   System.out.println("BasinFleshOwnershipTest: PASS (real receipts/accounting, stubbed world and simulated callbacks)");
  }finally{NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
