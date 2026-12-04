import com.carnis.mod.block.entity.BiomassRemainsBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.world.HiveRemainsSettlement;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;

public final class HiveRemainsSafetyTest {
 static void check(boolean b,String message){if(!b)throw new AssertionError(message);}
 static BiomassRemainsBlockEntity place(ServerLevel level,BlockPos pos,UUID prey){
  var be=new BiomassRemainsBlockEntity();be.prey=prey;be.size=PreyYieldPolicy.Size.NORMAL;
  level.testStates.put(pos,ModBlocks.BIOMASS_REMAINS.get().defaultBlockState());level.testBlockEntities.put(pos,be);return be;
 }
 public static void main(String[] args)throws Exception{
  var root=Files.createTempDirectory("remains-safety-");
  try{
   var level=new ServerLevel(new MinecraftServer(root),"overworld");var eater=new Mob();eater.testLevel=level;level.testEntities.put(eater.getUUID(),eater);
   var seed=UUID.randomUUID();check(HiveFocusGame.infect(level,seed,eater,new BlockPos(0,64,0)),"hive");
   var data=HiveEconomyStore.attachExisting(level);UUID hive=data.starter(seed).plan().hive();long initial=data.available(hive);
   var p=new BlockPos(20,64,0);UUID prey=UUID.randomUUID();place(level,p,prey);
   level.testEntities.remove(eater.getUUID());check(!HiveRemainsSettlement.mayConsume(level,eater,p),"unloaded/unregistered exact eater denied");level.testEntities.put(eater.getUUID(),eater);
   eater.testLevel=new ServerLevel(new MinecraftServer(root),"other");check(!HiveRemainsSettlement.mayConsume(level,eater,p),"different dimension denied");eater.testLevel=level;
   var hold=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,p.asLong(),UUID.randomUUID());
   check(data.beginSpend(hold)==HiveSpendJournal.Result.APPLIED && !HiveRemainsSettlement.consume(level,eater,p)
      && level.getBlockState(p).is(ModBlocks.BIOMASS_REMAINS.get()),"held position not removed");
   check(data.settleSpend(hold.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"hold released");
   var neighbor=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,p.above().asLong(),UUID.randomUUID());
   check(data.beginSpend(neighbor)==HiveSpendJournal.Result.APPLIED && !HiveRemainsSettlement.mayConsume(level,eater,p),"adjacent claim freezes feeding");
   check(data.settleSpend(neighbor.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"neighbor released");
   level.testRemoveHook=()->place(level,p,prey);
   check(!HiveRemainsSettlement.consume(level,eater,p) && data.preyReceipt(prey)==null && data.available(hive)==initial,"replacement during remove cannot award");level.testRemoveHook=null;
   level.testRemoveHook=()->eater.alive=false;
   check(!HiveRemainsSettlement.consume(level,eater,p) && data.preyReceipt(prey)==null && data.available(hive)==initial,"dead feeder after removal receives no award");level.testRemoveHook=null;eater.alive=true;
   place(level,p,prey);level.testRemoveHook=()->level.testEntities.remove(eater.getUUID());
   check(!HiveRemainsSettlement.consume(level,eater,p) && data.preyReceipt(prey)==null,"replaced/unloaded feeder after remove denied");level.testRemoveHook=null;level.testEntities.put(eater.getUUID(),eater);
   var changing=place(level,p,prey);level.testRemoveHook=()->changing.prey=UUID.randomUUID();
   check(!HiveRemainsSettlement.consume(level,eater,p) && data.preyReceipt(prey)==null,"provenance changed during removal denies old receipt");level.testRemoveHook=null;
   place(level,p,prey);level.testRemoveHook=()->level.testBlockEntities.put(p,new Object());
   check(!HiveRemainsSettlement.consume(level,eater,p) && data.preyReceipt(prey)==null,"air with block entity is uncertain");level.testRemoveHook=null;level.testBlockEntities.remove(p);
   place(level,p,prey);
   var late=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,p.asLong(),UUID.randomUUID());
   level.testRemoveHook=()->check(data.beginSpend(late)==HiveSpendJournal.Result.APPLIED,"reentrant claim");
   check(!HiveRemainsSettlement.consume(level,eater,p) && data.preyReceipt(prey)==null,"new claim after removal prevents credit");level.testRemoveHook=null;
   check(data.settleSpend(late.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"late claim released");
   place(level,p,prey);check(data.awardPreyKill(prey,hive,PreyYieldPolicy.Size.NORMAL),"advance");
   check(HiveRemainsSettlement.consume(level,eater,p),"verified consume");
   var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
   check(disk.preyReceipt(prey).finalized() && disk.available(hive)==initial+20,"receipt and full net reward durable before success");
   place(level,p,prey);check(!HiveRemainsSettlement.consume(level,eater,p),"restored/copy prey cannot pay again with persisted receipt");
   var nestedPos=p.offset(12,0,0);var duplicatePos=p.offset(16,0,0);UUID nestedPrey=UUID.randomUUID();
   place(level,nestedPos,nestedPrey);place(level,duplicatePos,nestedPrey);boolean[] nestedSuccess={false};
   level.testRemoveHook=()->{level.testRemoveHook=null;nestedSuccess[0]=HiveRemainsSettlement.consume(level,eater,duplicatePos);};
   check(!HiveRemainsSettlement.consume(level,eater,nestedPos) && nestedSuccess[0] && data.available(hive)==initial+40,
       "reentrant duplicate pays once and outer caller gets no progress");
   check(HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat")).preyReceipt(nestedPrey).finalized(),"nested receipt durable");
   var lostPos=p.offset(8,0,0);UUID uncertainPrey=UUID.randomUUID();place(level,lostPos,uncertainPrey);data.flushDurably();
   NbtIo.failWrites=true;
   try{check(!HiveRemainsSettlement.consume(level,eater,lostPos) && data.isWriteFailed(),"write failure is not successful feeding");}
   finally{NbtIo.failWrites=false;}
   check(level.getBlockState(lostPos).isAir() && data.preyReceipt(uncertainPrey).finalized(),"failed save leaves removed remains and uncertain in-memory credit");
   var afterFailure=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
   check(afterFailure.preyReceipt(uncertainPrey)==null && afterFailure.available(hive)==initial+40,"injected pre-rename failure left old durable snapshot");
   place(level,lostPos,uncertainPrey);check(!HiveRemainsSettlement.consume(level,eater,lostPos),"quarantined ledger cannot pay or remove again");
   System.out.println("HiveRemainsSafetyTest: PASS (real settlement; stubbed world, callbacks and fake NBT)");
  }finally{NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
