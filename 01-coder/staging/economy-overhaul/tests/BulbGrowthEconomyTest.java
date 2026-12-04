import com.carnis.mod.economy.*;
import com.carnis.mod.block.FleshBulbBlock;
import com.carnis.mod.block.entity.FleshBulbBlockEntity;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.List;
import java.util.UUID;

public final class BulbGrowthEconomyTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static class F {
  final ServerLevel l; final Mob host=new Mob(); final HiveEconomyData data; final UUID hive;
  final BlockPos flesh=new BlockPos(5,64,0), target=flesh.above();
  final BlockState bulb=ModBlocks.FLESH_BULB.get().defaultBlockState().setValue(FleshBulbBlock.HANGING,false);
  final java.nio.file.Path file;
  F(MinecraftServer server,java.nio.file.Path root,String dimension)throws Exception {
   l=new ServerLevel(server,dimension);host.testLevel=l;l.testEntities.put(host.getUUID(),host);
   var seed=UUID.randomUUID();check(HiveFocusGame.infect(l,seed,host,new BlockPos(0,64,0)),"focus");
   data=HiveEconomyStore.attachExisting(l);hive=data.starter(seed).plan().hive();
   var old=new BlockState();old.type=new Object();l.testStates.put(flesh,old);
   check(SeedFleshEconomy.seed(l,host,flesh,old),"paid living flesh");l.testSetCalls=0;
   file=root.resolve(dimension+"/data/carnis_hive_economy_v6.dat");
  }
  boolean grow(){return BulbGrowthEconomy.grow(l,flesh,target,bulb,()->true);}
 }
 public static void main(String[]args)throws Exception{
  var root=Files.createTempDirectory("bulb-grow-");
  try{
   var server=new MinecraftServer(root);var f=new F(server,root,"success");
   var flesh=(FleshTransitionBlockEntity)f.l.getBlockEntity(f.flesh);var origin=flesh.economicInstanceId();
   f.l.testSetHook=()->{
    var b=(FleshBulbBlockEntity)f.l.getBlockEntity(f.target);
    check(!BulbConstructionEconomy.legacyHatchAllowed(f.l,f.target,b),"unbound callback cannot hatch free");
    check(!f.grow(),"reentrant paid growth denied");
    try{var disk=HiveEconomyData.openExisting(f.file);
     check(disk.held(f.hive)==5 && disk.claimsSpendPosition(f.flesh.asLong()) && disk.claimsSpendPosition(f.target.asLong()),"durable claim on source and target");
    }catch(Exception e){throw new RuntimeException(e);}
   };
   check(f.grow(),"verified tissue grows paid bulb");f.l.testSetHook=null;
   var bulb=(FleshBulbBlockEntity)f.l.getBlockEntity(f.target);UUID tx=bulb.economicInstanceId();
   var disk=HiveEconomyData.openExisting(f.file);var plan=disk.spend(tx).plan();
   check(disk.available(f.hive)==140 && disk.held(f.hive)==0 && disk.spend(tx).state()==HiveSpendJournal.State.COMMITTED
       && plan.action()==HiveSpendJournal.Action.GROW_BULB && plan.sourcePosition()==f.flesh.asLong()
       && origin.equals(plan.sourceInstance()) && tx.equals(f.data.block(f.target.asLong()).instance())
       && f.hive.equals(bulb.economicHiveId()),"growth receipt, source, owner and price");
   check(BulbBirthEconomy.hatch(f.l,f.target,bulb,List.of(new Mob()))==BulbBirthEconomy.Outcome.HATCHED
        && f.data.available(f.hive)==115,"future tendril separately costs 25");

   var poor=new F(server,root,"poor");check(poor.data.tryReserve(poor.hive,UUID.randomUUID(),142,TreasuryLedger.Priority.GROWTH),"funds reduced");
   check(!poor.grow() && poor.l.testSetCalls==0 && poor.data.available(poor.hive)==3,"insufficient funds blocks placement");
   var reserve=new F(server,root,"reserve");var heartPos=new BlockPos(20,64,0);
   var heart=new com.carnis.mod.block.entity.PulsingHeartBlockEntity(heartPos);reserve.l.testBlockEntities.put(heartPos,heart);
   check(HiveFocusGame.mature(reserve.l,reserve.host,heart) && reserve.data.reserve(reserve.hive)==100,"reserve activated");
   check(reserve.data.tryReserve(reserve.hive,UUID.randomUUID(),41,TreasuryLedger.Priority.GROWTH),"funds near reserve");
   check(!reserve.grow() && reserve.l.testSetCalls==0 && reserve.data.available(reserve.hive)==104,"growth cannot consume reserve");
   var cancel=new F(server,root,"cancel");int[] calls={0};
   check(!BulbGrowthEconomy.grow(cancel.l,cancel.flesh,cancel.target,cancel.bulb,()->++calls[0]==1)
        && cancel.l.testSetCalls==0 && cancel.data.available(cancel.hive)==145 && cancel.data.held(cancel.hive)==0,"predicate changes before mutation refund");
   check(cancel.grow(),"refund permits retry");
   var before=new F(server,root,"before");var oldSource=(FleshTransitionBlockEntity)before.l.getBlockEntity(before.flesh);
   var oldTag=oldSource.saveForTest();int[] checks={0};
   check(!BulbGrowthEconomy.grow(before.l,before.flesh,before.target,before.bulb,()->{
      if (++checks[0]==2) {var replacement=new FleshTransitionBlockEntity();replacement.loadForTest(oldTag);before.l.testBlockEntities.put(before.flesh,replacement);}
      return true;
   }) && before.l.testSetCalls==0 && before.data.held(before.hive)==0 && before.data.available(before.hive)==145,
      "reentrant source replacement before mutation refunded");
   var swapped=new F(server,root,"swap");var original=(FleshTransitionBlockEntity)swapped.l.getBlockEntity(swapped.flesh);var saved=original.saveForTest();
   swapped.l.testSetHook=()->{var copy=new FleshTransitionBlockEntity();copy.loadForTest(saved);swapped.l.testBlockEntities.put(swapped.flesh,copy);};
   check(!swapped.grow() && swapped.data.held(swapped.hive)==5,"source replacement with copied NBT retains hold");
   var unbound=(FleshBulbBlockEntity)swapped.l.getBlockEntity(swapped.target);
   check(unbound.economicHiveId()==null && !BulbConstructionEconomy.legacyHatchAllowed(swapped.l,swapped.target,unbound),"uncertain result cannot hatch free");
   disk=HiveEconomyData.openExisting(swapped.file);
   check(disk.held(swapped.hive)==5 && disk.claimsSpendPosition(swapped.flesh.asLong()) && disk.claimsSpendPosition(swapped.target.asLong()),"holds survive reload");
   var failed=new F(server,root,"failed");failed.l.testSetBlockSucceeds=false;
   check(!failed.grow() && failed.data.held(failed.hive)==5 && failed.data.hasPendingSpend(failed.hive,HiveSpendJournal.Action.GROW_BULB),"setter rejection keeps hold");
   failed.l.testSetBlockSucceeds=true;
   var other=failed.flesh.offset(6,0,0);var old=new BlockState();old.type=new Object();failed.l.testStates.put(other,old);
   check(SeedFleshEconomy.seed(failed.l,failed.host,other,old),"second paid source");int setCalls=failed.l.testSetCalls;
   check(!BulbGrowthEconomy.grow(failed.l,other,other.above(),failed.bulb,()->true) && failed.l.testSetCalls==setCalls,"pending growth blocks hive retry");
   var thrown=new F(server,root,"thrown");thrown.l.testSetThrowsAfter=true;
   check(!thrown.grow() && thrown.data.held(thrown.hive)==5,"throw after placement retains hold");
   unbound=(FleshBulbBlockEntity)thrown.l.getBlockEntity(thrown.target);
   check(!BulbConstructionEconomy.legacyHatchAllowed(thrown.l,thrown.target,unbound),"failed output fenced");
   var io=new F(server,root,"io");NbtIo.failWrites=true;
   try{check(!io.grow() && io.l.testSetCalls==0 && io.data.isWriteFailed(),"hold write failure before world change");}finally{NbtIo.failWrites=false;}
   var settleFail=new F(server,root,"settle-fail");settleFail.l.testSetHook=()->NbtIo.failWrites=true;
   try {check(!settleFail.grow() && settleFail.data.isWriteFailed(),"settlement write failure is uncertain");}
   finally {NbtIo.failWrites=false;settleFail.l.testSetHook=null;}
   var liveBulb=(FleshBulbBlockEntity)settleFail.l.getBlockEntity(settleFail.target);
   check(liveBulb.economicHiveId()!=null && BulbBirthEconomy.hatch(settleFail.l,settleFail.target,liveBulb,List.of(new Mob()))==BulbBirthEconomy.Outcome.BLOCKED,
       "bound output cannot hatch through quarantined economy");
   disk=HiveEconomyData.openExisting(settleFail.file);
   check(disk.held(settleFail.hive)==5 && disk.claimsSpendPosition(settleFail.target.asLong()),"failed settlement leaves pre-rename hold on disk");
   var ghost=new F(server,root,"ghost");ghost.l.testUnloaded.add(ghost.flesh);check(!ghost.grow() && ghost.l.testSetCalls==0,"unloaded source denied");
   ghost.l.testUnloaded.clear();ghost.l.testBlockEntities.put(ghost.flesh,new FleshTransitionBlockEntity());
   check(!ghost.grow() && ghost.l.testSetCalls==0,"unbound source cannot use paid path");
   var bad=new F(server,root,"bad");var planId=UUID.randomUUID();var sourceId=UUID.randomUUID();
   try {new HiveSpendJournal.Plan(planId,bad.hive,HiveSpendJournal.Action.GROW_BULB,5,bad.target.asLong(),planId,bad.flesh.offset(1,0,0).asLong(),sourceId);throw new AssertionError("bad source geometry accepted");}
   catch(IllegalArgumentException expected) { }
   try {new HiveSpendJournal.Plan(planId,bad.hive,HiveSpendJournal.Action.GROW_BULB,5,bad.target.asLong(),UUID.randomUUID(),bad.flesh.asLong(),sourceId);throw new AssertionError("bad output identity accepted");}
   catch(IllegalArgumentException expected) { }
   try {new HiveSpendJournal.Plan(planId,bad.hive,HiveSpendJournal.Action.GROW_BULB,6,bad.target.asLong(),planId,bad.flesh.asLong(),sourceId);throw new AssertionError("bad price accepted");}
   catch(IllegalArgumentException expected) { }

   check(!BulbGrowthEconomy.grow(bad.l,bad.flesh,bad.target.offset(1,0,0),bad.bulb,()->true),"only directly above");
   var hanging=ModBlocks.FLESH_BULB.get().defaultBlockState().setValue(FleshBulbBlock.HANGING,true);
   check(!BulbGrowthEconomy.grow(bad.l,bad.flesh,bad.target,hanging,()->true),"hanging bulbs denied");
   var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),bad.hive,HiveSpendJournal.Action.INFECT_BLOCK,bad.target.asLong(),UUID.randomUUID());
   check(bad.data.beginSpend(claim)==HiveSpendJournal.Result.APPLIED && !bad.grow(),"target claim blocks growth");
   System.out.println("BulbGrowthEconomyTest: PASS (real growth accounting; stubbed world, fake NBT)");
  }finally{NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
