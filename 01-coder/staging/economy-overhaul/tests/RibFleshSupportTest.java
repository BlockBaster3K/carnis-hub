import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;

public final class RibFleshSupportTest {
 static void check(boolean v,String m){if(!v)throw new AssertionError(m);}
 static class Env {
  final ServerLevel level; final Mob builder=new Mob(), other=new Mob(); final HiveEconomyData data; final UUID hive, foreign;
  final BlockPos pos=new BlockPos(50,64,50); final RibEconomy.Axis axis;
  Env(MinecraftServer s,String dimension,RibEconomy.Axis axis)throws Exception {
   level=new ServerLevel(s,dimension);this.axis=axis;
   var seed=UUID.randomUUID();var seed2=UUID.randomUUID();
   check(HiveFocusGame.infect(level,seed,builder,new BlockPos(0,64,0)) && HiveFocusGame.infect(level,seed2,other,new BlockPos(100,64,0)),"hives");
   data=HiveEconomyStore.attachExisting(level);hive=data.starter(seed).plan().hive();foreign=data.starter(seed2).plan().hive();
   check(data.credit(hive,500) && data.credit(foreign,500),"fund");RibEconomyTest.site(level,pos);
  }
  BlockPos support(int i){return RibEconomy.cell(pos,axis,i).offset(0,-1,0);}
  FleshTransitionBlockEntity flesh(int i){return (FleshTransitionBlockEntity)level.getBlockEntity(support(i));}
  void legacy(int i,ModBlocks.Entry type){level.testStates.put(support(i),type.defaultBlockState());level.testBlockEntities.put(support(i),new FleshTransitionBlockEntity());}
  void seed(int i,Mob who){var p=support(i);var ground=new BlockState();ground.type=new Object();ground.solid=true;level.testStates.put(p,ground);level.testBlockEntities.remove(p);check(SeedFleshEconomy.seed(level,who,p,ground),"seed support");}
  boolean may(){return RibEconomy.mayBuild(level,pos,builder,axis);}
  RibEconomy.Ticket begin(){return RibEconomy.begin(level,pos,builder,axis);}
  boolean start(RibEconomy.Ticket t){return RibEconomy.start(level,pos,builder,t);}
  void place(RibEconomy.Ticket t){RibEconomyTest.placePaid(level,pos,axis,builder,t);}
  void cloneFlesh(int i){var f=new FleshTransitionBlockEntity();f.loadForTest(flesh(i).saveForTest());level.testBlockEntities.put(support(i),f);}
 }
 public static void main(String[]args)throws Exception {
  var root=Files.createTempDirectory("rib-flesh-support-");
  try {var server=new MinecraftServer(root);
   for(var axis:RibEconomy.Axis.values()) for(int i=-2;i<=2;i++){
    var e=new Env(server,"check-"+axis+i,axis); e.seed(i,e.other);
    check(e.foreign.equals(SeedFleshEconomy.owner(e.level,e.support(i))) && !e.may() && e.begin()==null,"foreign flesh denied "+axis+" "+i);
    if(i!=0)check(RibEconomy.chooseAxis(e.level,e.pos,e.builder)!=axis,"alternate axis skips foreign side");
    e.seed(i,e.builder);check(e.hive.equals(SeedFleshEconomy.owner(e.level,e.support(i))) && e.may(),"own flesh accepted "+axis+" "+i);
    var t=e.begin();check(t!=null && e.start(t),"own tx claim allowed");
    e.place(t);check(RibEconomy.bindBuilt(e.level,e.pos,e.builder,t) && RibEconomy.finish(e.level,e.pos,e.builder,t),"paid build completes");
   }
   for(var axis:RibEconomy.Axis.values()){
    var e=new Env(server,"bad-"+axis,axis);e.legacy(2,ModBlocks.LIVING_FLESH);var tag=new CompoundTag();tag.putUUID("carnis:economy_hive",e.hive);e.flesh(2).loadForTest(tag);
    check(!e.may(),"corrupt side rejected");e.legacy(2,ModBlocks.LIVING_FLESH);check(e.flesh(2).bindEconomicIdentity(e.hive,UUID.randomUUID()) && !e.may(),"unproven owner rejected");
    e.legacy(2,ModBlocks.LIVING_FLESH);check(e.may(),"unbound legacy allowed");
    for(var variant:new ModBlocks.Entry[]{ModBlocks.FIREPROOF_FLESH,ModBlocks.OSSIFIED_FLESH}) {
     e.legacy(2,variant);check(e.may(),"legacy hardened allowed");e.flesh(2).loadForTest(tag);
     check(!e.may(),"corrupt hardened denied");
    }
    e.legacy(2,ModBlocks.LIVING_FLESH);
    e.level.testUnloaded.add(e.support(2));check(!e.may(),"unloaded flesh denied");e.level.testUnloaded.clear();
    var held=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),e.foreign,HiveSpendJournal.Action.INFECT_BLOCK,e.support(2).asLong(),UUID.randomUUID());
    check(e.data.beginSpend(held)==HiveSpendJournal.Result.APPLIED && !e.may(),"side claim denied");
    check(e.data.settleSpend(held.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release claim");
    var before=new Env(server,"before-"+axis,axis);before.legacy(-1,ModBlocks.LIVING_FLESH);var t=before.begin();check(t!=null,"hold");before.cloneFlesh(-1);
    check(!before.start(t) && RibEconomy.cancelBeforeStart(before.level,before.pos,t) && before.data.held(before.hive)==0,"pre-start replacement refunded");
    var during=new Env(server,"during-"+axis,axis);during.legacy(1,ModBlocks.LIVING_FLESH);t=during.begin();check(t!=null && during.start(t),"start");
    RibEconomyTest.placeOne(during.level,during.pos,axis,during.builder,t,-2);during.cloneFlesh(1);
    check(!RibEconomy.canPlacePart(during.level,during.pos,during.builder,t,-1) && !RibEconomy.cancelBeforeStart(during.level,during.pos,t) && during.data.held(during.hive)==100,"post-start replacement retains hold");
    var disk=HiveEconomyData.openExisting(root.resolve("during-"+axis+"/data/carnis_hive_economy_v6.dat"));
    check(disk.held(during.hive)==100 && disk.claimsSpendPosition(during.support(1).asLong()),"hold survives reload");
    var changed=new Env(server,"changed-"+axis,axis);t=changed.begin();check(t!=null && changed.start(t),"nonflesh start");changed.legacy(1,ModBlocks.LIVING_FLESH);
    check(!RibEconomy.canPlacePart(changed.level,changed.pos,changed.builder,t,-2),"new flesh cannot bypass snapshot");
    var bind=new Env(server,"bind-"+axis,axis);bind.legacy(2,ModBlocks.LIVING_FLESH);t=bind.begin();check(t!=null && bind.start(t),"bind start");bind.place(t);bind.cloneFlesh(2);
    check(!RibEconomy.bindBuilt(bind.level,bind.pos,bind.builder,t) && bind.data.held(bind.hive)==100,"changed support prevents binding");
    var end=new Env(server,"end-"+axis,axis);end.legacy(-2,ModBlocks.LIVING_FLESH);t=end.begin();check(t!=null && end.start(t),"finish start");end.place(t);
    check(RibEconomy.bindBuilt(end.level,end.pos,end.builder,t),"bind");end.cloneFlesh(-2);
    check(!RibEconomy.finish(end.level,end.pos,end.builder,t) && end.data.held(end.hive)==100,"changed support prevents settlement");
   }
   // Exercise actual paid reinfection receipts for both hardened variants on a side support.
   for(int k=0;k<2;k++){
    var type=k==0?ModBlocks.CALCIFIED_STONE:ModBlocks.POROUS_BONE_BLOCK;
    var out=k==0?ModBlocks.FIREPROOF_FLESH:ModBlocks.OSSIFIED_FLESH;
    var f=ReinfectBufferEconomyTest.fixture(root,"hardened-"+k,type,Direction.NORTH);
    f.level().testSetHook=()->ReinfectBufferEconomyTest.removeSource(f);
    check(ReinfectBufferEconomy.convert(f.level(),f.source(),Direction.NORTH,f.buffer(),out.defaultBlockState(),()->true),"reinfect hardened");f.level().testSetHook=null;
    var owner=new Mob();var foreignBuilder=new Mob();check(HiveFocusGame.bindProduced(f.level(),f.hive(),owner),"own builder");
    var otherSeed=UUID.randomUUID();check(HiveFocusGame.infect(f.level(),otherSeed,foreignBuilder,new BlockPos(90,64,0)),"foreign builder");
    check(f.data().credit(f.hive(),500),"fund hardened");var support=f.target();var pos=support.above().offset(-2,0,0);
    var savedState=f.level().getBlockState(support);var savedEntity=f.level().getBlockEntity(support);
    RibEconomyTest.site(f.level(),pos);f.level().testStates.put(support,savedState);f.level().testBlockEntities.put(support,savedEntity);
    check(f.hive().equals(SeedFleshEconomy.owner(f.level(),support)) && RibEconomy.mayBuild(f.level(),pos,owner,RibEconomy.Axis.X),"own hardened support accepted");
    var wrong=k==0?ModBlocks.OSSIFIED_FLESH:ModBlocks.FIREPROOF_FLESH;
    f.level().testStates.put(support,wrong.defaultBlockState());check(!RibEconomy.mayBuild(f.level(),pos,owner,RibEconomy.Axis.X),"receipt tied to flesh variant");f.level().testStates.put(support,savedState);
    check(!RibEconomy.mayBuild(f.level(),pos,foreignBuilder,RibEconomy.Axis.X),"foreign hardened support denied");
    var t=RibEconomy.begin(f.level(),pos,owner,RibEconomy.Axis.X);check(t!=null && RibEconomy.start(f.level(),pos,owner,t),"hardened own claim accepted");
    RibEconomyTest.placePaid(f.level(),pos,RibEconomy.Axis.X,owner,t);
    check(RibEconomy.bindBuilt(f.level(),pos,owner,t) && RibEconomy.finish(f.level(),pos,owner,t),"hardened build completes");
   }
   System.out.println("RibFleshSupportTest: PASS (real receipts/accounting, stubbed world and simulated callbacks)");
  }finally{NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
