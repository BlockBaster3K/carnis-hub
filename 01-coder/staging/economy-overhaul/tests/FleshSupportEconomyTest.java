import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.economy.*;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;

public final class FleshSupportEconomyTest {
 static void check(boolean b,String message){if(!b)throw new AssertionError(message);}
 static class Env {
  final ServerLevel level; final Mob a=new Mob(), b=new Mob(); final HiveEconomyData data; final UUID hive, foreign;
  final BlockPos support=new BlockPos(10,64,0), pos;
  Env(MinecraftServer server,String name,int kind)throws Exception {
   level=new ServerLevel(server,name);var seed=UUID.randomUUID();var seed2=UUID.randomUUID();
   check(HiveFocusGame.infect(level,seed,a,new BlockPos(0,64,0)) && HiveFocusGame.infect(level,seed2,b,new BlockPos(100,64,0)),"hives");
   data=HiveEconomyStore.attachExisting(level);hive=data.starter(seed).plan().hive();foreign=data.starter(seed2).plan().hive();
   check(data.credit(hive,500) && data.credit(foreign,500),"fund");
   pos=kind<2?support:support.above();
   if(kind==0)SpireEconomyTest.site(level,support);
   if(kind==1)WhipEconomyTest.site(level,support);
   if(kind==2)BloomerEconomyTest.site(level,pos);
   if(kind==3)SynapticPylonEconomyTest.site(level,pos);
  }
  boolean may(int k){return switch(k){case 0->SpireEconomy.mayBuild(level,pos,a);case 1->WhipEconomy.mayBuild(level,pos,a);case 2->BloomerEconomy.mayBuild(level,pos,a);default->SynapticPylonEconomy.mayBuild(level,pos,a);};}
  Object begin(int k){return switch(k){case 0->SpireEconomy.begin(level,pos,a);case 1->WhipEconomy.begin(level,pos,a);case 2->BloomerEconomy.begin(level,pos,a);default->SynapticPylonEconomy.begin(level,pos,a);};}
  boolean start(int k,Object t){return switch(k){case 0->SpireEconomy.start(level,pos,a,(SpireEconomy.Ticket)t);case 1->WhipEconomy.start(level,pos,a,(WhipEconomy.Ticket)t);case 2->BloomerEconomy.start(level,pos,a,(BloomerEconomy.Ticket)t);default->SynapticPylonEconomy.start(level,pos,a,(SynapticPylonEconomy.Ticket)t);};}
  boolean cancel(int k,Object t){return switch(k){case 0->SpireEconomy.cancelBeforeStart(level,pos,(SpireEconomy.Ticket)t);case 1->WhipEconomy.cancelBeforeStart(level,pos,(WhipEconomy.Ticket)t);case 2->BloomerEconomy.cancelBeforeStart(level,pos,(BloomerEconomy.Ticket)t);default->SynapticPylonEconomy.cancelBeforeStart(level,pos,(SynapticPylonEconomy.Ticket)t);};}
  boolean bind(int k,Object t){return switch(k){case 0->SpireEconomy.bindBuilt(level,pos,a,(SpireEconomy.Ticket)t);case 1->WhipEconomy.bindBuilt(level,pos,a,(WhipEconomy.Ticket)t);case 2->BloomerEconomy.bindBuilt(level,pos,a,(BloomerEconomy.Ticket)t);default->SynapticPylonEconomy.bindBuilt(level,pos,a,(SynapticPylonEconomy.Ticket)t);};}
  boolean finish(int k,Object t){return switch(k){case 0->SpireEconomy.finish(level,pos,a,(SpireEconomy.Ticket)t);case 1->WhipEconomy.finish(level,pos,a,(WhipEconomy.Ticket)t);case 2->BloomerEconomy.finish(level,pos,a,(BloomerEconomy.Ticket)t);default->SynapticPylonEconomy.finish(level,pos,a,(SynapticPylonEconomy.Ticket)t);};}
  void place(int k,Object t){if(k==0)SpireEconomyTest.placePaid(level,pos,a,(SpireEconomy.Ticket)t);if(k==1)WhipEconomyTest.placePaid(level,pos,a,(WhipEconomy.Ticket)t);if(k==2)BloomerEconomyTest.place(level,pos);if(k==3)SynapticPylonEconomyTest.placePaid(level,pos,a,(SynapticPylonEconomy.Ticket)t);}
  FleshTransitionBlockEntity flesh(){return (FleshTransitionBlockEntity)level.getBlockEntity(support);}
  void replaceCopy(){var f=new FleshTransitionBlockEntity();f.loadForTest(flesh().saveForTest());level.testBlockEntities.put(support,f);}
  void seed(Mob who){var old=new BlockState();old.type=new Object();level.testStates.put(support,old);level.testBlockEntities.remove(support);check(SeedFleshEconomy.seed(level,who,support,old),"seed flesh");}
 }
 public static void main(String[] args)throws Exception {
  var root=Files.createTempDirectory("flesh-support-");
  try {var server=new MinecraftServer(root);
   for(int k=0;k<4;k++){
    var e=new Env(server,"identities"+k,k);check(e.may(k),"legacy accepted "+k);
    var partial=new CompoundTag();partial.putUUID("carnis:economy_hive",e.hive);e.flesh().loadForTest(partial);
    check(!e.may(k) && e.begin(k)==null,"corrupt identity denied "+k);
    e.level.testBlockEntities.put(e.support,new FleshTransitionBlockEntity());check(e.flesh().bindEconomicIdentity(e.hive,UUID.randomUUID()),"spoof");
    check(!e.may(k),"unproven self identity denied "+k);
    e.level.testBlockEntities.put(e.support,new FleshTransitionBlockEntity());check(e.flesh().bindEconomicIdentity(e.foreign,UUID.randomUUID()),"foreign spoof");
    check(!e.may(k),"unproven foreign identity denied "+k);
    e.level.testBlockEntities.put(e.support,new FleshTransitionBlockEntity());e.seed(e.b);
    check(e.foreign.equals(SeedFleshEconomy.owner(e.level,e.support)) && !e.may(k),"confirmed foreign flesh denied "+k);
    e.seed(e.a);check(e.hive.equals(SeedFleshEconomy.owner(e.level,e.support)) && e.may(k),"confirmed own flesh accepted "+k);
    var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),e.foreign,HiveSpendJournal.Action.INFECT_BLOCK,e.support.asLong(),UUID.randomUUID());
    check(e.data.beginSpend(claim)==HiveSpendJournal.Result.APPLIED && !e.may(k),"support claim denied "+k);
    check(e.data.settleSpend(claim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release claim");
    e.level.testUnloaded.add(e.support);check(!e.may(k),"unloaded support denied "+k);e.level.testUnloaded.clear();
    check(e.data.bindBlock(e.support.asLong(),UUID.randomUUID(),e.foreign,HiveOwnership.BlockKind.ORGAN) && !e.may(k),"existing index denied "+k);
    var existing=e.data.block(e.support.asLong());check(e.data.removeBlock(e.support.asLong(),existing.instance()),"remove test index");
    check(FleshSupportEconomy.capture(e.level,e.support,e.hive,UUID.randomUUID())==null,"nonexistent own hold rejected "+k);
    var ticket=e.begin(k);check(ticket!=null && e.start(k,ticket),"own hold allowed "+k);e.place(k,ticket);
    check(e.bind(k,ticket) && e.finish(k,ticket),"own confirmed support can complete "+k);

    var pre=new Env(server,"before"+k,k);var t=pre.begin(k);check(t!=null,"before hold");pre.replaceCopy();
    check(!pre.start(k,t) && pre.cancel(k,t) && pre.data.held(pre.hive)==0,"source swap before mutation refunded "+k);
    var during=new Env(server,"during"+k,k);t=during.begin(k);check(t!=null && during.start(k,t),"during start");during.place(k,t);during.replaceCopy();
    check(!during.bind(k,t) && !during.cancel(k,t) && during.data.held(during.hive)>0,"source swap after mutation retains hold "+k);
    var disk=HiveEconomyData.openExisting(root.resolve("during"+k+"/data/carnis_hive_economy_v6.dat"));
    check(disk.held(during.hive)>0 && disk.claimsSpendPosition(during.support.asLong()),"uncertain hold persisted "+k);
    var after=new Env(server,"after"+k,k);t=after.begin(k);check(t!=null && after.start(k,t),"after start");after.place(k,t);check(after.bind(k,t),"bind before swap");after.replaceCopy();
    check(!after.finish(k,t) && after.data.held(after.hive)>0,"source swap after bind retains hold "+k);
   }
   System.out.println("FleshSupportEconomyTest: PASS (real accounting, stubbed world and simulated replacement)");
  }finally {NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
