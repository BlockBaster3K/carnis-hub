import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;

public final class RibContactFenceTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 public static void main(String[]args)throws Exception{
  var root=Files.createTempDirectory("rib-contact-");
  try{
   var l=new ServerLevel(new MinecraftServer(root),"overworld");var builder=new Mob();var seed=UUID.randomUUID();
   check(HiveFocusGame.infect(l,seed,builder,new BlockPos(0,64,0)),"hive");var data=HiveEconomyStore.attachExisting(l);
   var hive=data.starter(seed).plan().hive();check(data.credit(hive,500),"fund");
   var legacy=new BlockPos(10,64,10);RibEconomyTest.part(l,legacy,RibEconomy.Axis.X,0);
   check(RibContactFence.allowed(l,legacy),"single unbound legacy segment allowed");
   var stale=UUID.randomUUID();check(data.bindBlock(legacy.asLong(),stale,hive,HiveOwnership.BlockKind.RIB),"stale index");
   check(!RibContactFence.allowed(l,legacy),"unbound segment cannot hide index");check(data.removeBlock(legacy.asLong(),stale),"clear stale index");
   var bad=new HiveStructureBlockEntity();var tag=new net.minecraft.nbt.CompoundTag();tag.putUUID("carnis:economy_hive",hive);bad.loadForTest(tag);
   var normal=l.testBlockEntities.put(legacy,bad);check(!RibContactFence.allowed(l,legacy),"corrupt NBT fails closed");l.testBlockEntities.put(legacy,normal);
   var pos=new BlockPos(30,64,30);RibEconomyTest.site(l,pos);var t=RibEconomy.begin(l,pos,builder,RibEconomy.Axis.X);
   check(t!=null && RibEconomy.start(l,pos,builder,t),"build start");RibEconomyTest.placePaid(l,pos,RibEconomy.Axis.X,builder,t);
   var side=RibEconomy.cell(pos,RibEconomy.Axis.X,2);check(!RibContactFence.allowed(l,side),"held unbound segment cannot damage");
   check(RibEconomy.bindBuilt(l,pos,builder,t) && !RibContactFence.allowed(l,side),"bound held segment cannot damage");
   check(RibEconomy.finish(l,pos,builder,t) && RibContactFence.allowed(l,side),"committed verified segment active");
   var originalSide=l.testBlockEntities.put(side,new HiveStructureBlockEntity());
   check(!RibContactFence.allowed(l,side),"unbound replacement at paid side cannot masquerade as legacy");
   var reloaded=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
   check(reloaded.hasIndexedRibAt(side.asLong()),"coordinate reverse index rebuilt on reload");l.testBlockEntities.put(side,originalSide);
   l.testUnloaded.add(pos);check(!RibContactFence.allowed(l,side),"unloaded center pauses bound segment");l.testUnloaded.clear();
   var otherSide=RibEconomy.cell(pos,RibEconomy.Axis.X,-2);l.testStates.put(otherSide,new net.minecraft.world.level.block.state.BlockState());l.testBlockEntities.remove(otherSide);
   check(RibContactFence.allowed(l,side),"one broken independent segment does not disable other segments");
   var be=(HiveStructureBlockEntity)l.getBlockEntity(side);var copy=new HiveStructureBlockEntity();copy.loadForTest(be.saveForTest());
   var copied=new BlockPos(50,64,50);l.testStates.put(copied,ModBlocks.RIB_BARRICADE.get().defaultBlockState());l.testBlockEntities.put(copied,copy);
   check(!RibContactFence.allowed(l,copied),"copied NBT outside planned line denied");
   var temp=UUID.randomUUID();var nearPlan=HiveSpendJournal.Plan.initialPriceAt(temp,hive,HiveSpendJournal.Action.INFECT_BLOCK,side.asLong(),UUID.randomUUID());
   check(data.beginSpend(nearPlan)==HiveSpendJournal.Result.APPLIED && !RibContactFence.allowed(l,side),"new hold pauses contact");
   check(data.settleSpend(temp,HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED && RibContactFence.allowed(l,side),"contact resumes after release");
   var tx=UUID.randomUUID();var otherPos=new BlockPos(100,64,100);
   var duplicate=HiveSpendJournal.Plan.initialPriceAt(tx,hive,HiveSpendJournal.Action.BUILD_RIB_Z,otherPos.asLong(),be.economicInstanceId());
   check(data.beginSpend(duplicate)==HiveSpendJournal.Result.APPLIED && data.uniqueRibInstance(be.economicInstanceId())==null
         && !RibContactFence.allowed(l,side),"duplicate active identity fails closed");
   check(data.settleSpend(tx,HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED
         && data.uniqueRibInstance(be.economicInstanceId())!=null && RibContactFence.allowed(l,side),"refunded duplicate no longer ambiguous");
   RibEconomy.removed(l,pos);
   check(data.block(pos.asLong())==null && !RibContactFence.allowed(l,side),"destroyed center disables remaining bound segment");
   l.testBlockEntities.put(side,new HiveStructureBlockEntity());
   check(RibContactFence.allowed(l,side),"new unbound legacy segment allowed after central index removed");l.testBlockEntities.put(side,originalSide);
   check(data.bindBlock(pos.asLong(),be.economicInstanceId(),hive,HiveOwnership.BlockKind.RIB),"restore central index fixture");
   var tx2=UUID.randomUUID();duplicate=HiveSpendJournal.Plan.initialPriceAt(tx2,hive,HiveSpendJournal.Action.BUILD_RIB_Z,otherPos.asLong(),be.economicInstanceId());
   check(data.prepareSpendDurably(duplicate)==HiveSpendJournal.Result.APPLIED && data.settleSpend(tx2,HiveSpendJournal.Evidence.SUCCEEDED)==HiveSpendJournal.Result.APPLIED,"commit duplicate fixture");data.flushDurably();
   var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
   check(data.uniqueRibInstance(be.economicInstanceId())==null && disk.uniqueRibInstance(be.economicInstanceId())==null && !RibContactFence.allowed(l,side),"ambiguous reverse index rebuilt on reload");
   var uninitRoot=root.resolve("uninitialized");var uninit=new ServerLevel(new MinecraftServer(uninitRoot),"overworld");RibEconomyTest.part(uninit,legacy,RibEconomy.Axis.X,0);
   check(RibContactFence.allowed(uninit,legacy),"legacy uninitialized world allowed");
   var missingRoot=root.resolve("missing");Files.createDirectories(missingRoot.resolve("data"));Files.createFile(missingRoot.resolve("data/carnis_hive_economy_v6.initialized"));
   var missing=new ServerLevel(new MinecraftServer(missingRoot),"overworld");RibEconomyTest.part(missing,legacy,RibEconomy.Axis.X,0);
   check(!RibContactFence.allowed(missing,legacy),"missing initialized treasury fails closed");
   System.out.println("RibContactFenceTest: PASS (real journal and helper; stubbed world and fake NBT)");
  }finally{try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
