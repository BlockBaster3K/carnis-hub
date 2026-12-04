import com.carnis.mod.economy.*;
import com.carnis.mod.block.FleshIncineration;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.world.CarnisWorldData;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;

public final class DestructionFenceTest {
 static void check(boolean b,String message) { if(!b) throw new AssertionError(message); }
 public static void main(String[] args) throws Exception {
  var root=Files.createTempDirectory("destruction-fence-");
  try {
   var level=new ServerLevel(new MinecraftServer(root),"overworld"); var pos=new BlockPos(10,64,0);
   var living=ModBlocks.LIVING_FLESH.get().defaultBlockState();
   level.testStates.put(pos,living);level.testBlockEntities.put(pos,new FleshTransitionBlockEntity());
   check(FleshIncineration.tryBurn(level,pos,living),"uninitialized legacy tissue still burns");
   check(level.getBlockState(pos).is(ModBlocks.CHARRED_FLESH.get()),"charred result");
   check(CarnisWorldData.get(level).fireAdaptation==5 && CarnisWorldData.get(level).shockCalls==1,"legacy side effects preserved");
   var owner=new Mob();var origin=UUID.randomUUID();check(HiveFocusGame.infect(level,origin,owner,new BlockPos(0,64,0)),"hive");
   var data=HiveEconomyStore.attachExisting(level);UUID hive=data.starter(origin).plan().hive();
   level.testStates.put(pos,living);level.testBlockEntities.put(pos,new FleshTransitionBlockEntity());
   var tx=UUID.randomUUID();
   var hold=HiveSpendJournal.Plan.initialPriceAt(tx,hive,HiveSpendJournal.Action.SEED_FLESH,pos.asLong(),tx);
   check(data.beginSpend(hold)==HiveSpendJournal.Result.APPLIED,"own hold");
   int calls=level.testSetCalls;long fire=CarnisWorldData.get(level).fireAdaptation;
   level.testUnloaded.add(pos.offset(1,0,0));
   check(!FleshIncineration.tryBurn(level,pos,living) && level.testSetCalls==calls && CarnisWorldData.get(level).fireAdaptation==fire,"claimed flesh not burned and no side effects");
   level.testUnloaded.clear();
   check(data.settleSpend(tx,HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release claim");
   var adjacent=pos.offset(1,0,0);UUID tx2=UUID.randomUUID();
   level.testUnloaded.add(adjacent);check(DestructionFence.allowed(level,pos),"unclaimed unloaded neighbor does not block or load it");
   var nearby=HiveSpendJournal.Plan.initialPriceAt(tx2,hive,HiveSpendJournal.Action.INFECT_BLOCK,adjacent.asLong(),UUID.randomUUID());
   check(data.beginSpend(nearby)==HiveSpendJournal.Result.APPLIED && !DestructionFence.allowed(level,pos),"adjacent unresolved operation fenced even when chunk unavailable");
   check(data.settleSpend(tx2,HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED && DestructionFence.allowed(level,pos),"adjacent claim released");level.testUnloaded.clear();
   var far=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,pos.offset(2,0,0).asLong(),UUID.randomUUID());
   check(data.beginSpend(far)==HiveSpendJournal.Result.APPLIED && DestructionFence.allowed(level,pos),"two-block-away claim is outside local fence");
   check(data.settleSpend(far.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"far claim released");
   UUID parentId=UUID.randomUUID();var parent=pos.offset(20,0,0);check(data.credit(hive,500)&&data.bindBlock(parent.asLong(),parentId,hive,HiveOwnership.BlockKind.HEART),"promotion setup");
   var promotion=new HivePromotionJournal.Plan(UUID.randomUUID(),hive,parent.asLong(),parentId,adjacent.asLong(),UUID.randomUUID(),pos.offset(4,0,0).asLong(),UUID.randomUUID(),UUID.randomUUID(),200);
   check(data.beginPromotion(promotion)==HivePromotionJournal.Result.APPLIED && !DestructionFence.allowed(level,pos),"adjacent promotion fenced");
   check(data.abortPromotion(promotion.tx(),HivePromotionJournal.Evidence.ORIGINAL_ONLY)==HivePromotionJournal.Result.APPLIED,"promotion aborted");
   UUID stale=UUID.randomUUID();check(data.bindBlock(pos.asLong(),stale,hive,HiveOwnership.BlockKind.PILLAR),"conflicting block index");
   check(!DestructionFence.allowed(level,pos) && data.removeBlock(pos.asLong(),stale),"conflicting registry is not silently hidden");
   level.testUnloaded.add(pos);check(!DestructionFence.allowed(level,pos),"unloaded denied");level.testUnloaded.clear();
   var host=new BlockState();host.type=new Object();level.testStates.put(pos,host);level.testBlockEntities.remove(pos);
   long before=data.available(hive);
   level.testSetHook=()->check(!FleshIncineration.tryBurn(level,pos,level.getBlockState(pos)),"reentrant burn denied during seed callback");
   check(SeedFleshEconomy.seed(level,owner,pos,host),"paid tissue seed");level.testSetHook=null;
   UUID tissue= ((FleshTransitionBlockEntity)level.getBlockEntity(pos)).economicInstanceId();
   check(hive.equals(SeedFleshEconomy.owner(level,pos)) && data.available(hive)==before-5,"paid ownership");
   check(FleshIncineration.tryBurn(level,pos,level.getBlockState(pos)),"committed paid tissue still burns");
   check(SeedFleshEconomy.owner(level,pos)==null && data.spend(tissue).state()==HiveSpendJournal.State.COMMITTED && data.available(hive)==before-5,"no refund and old journal cannot prove charred flesh");
   check(!FleshIncineration.tryBurn(level,pos,living),"stale state cannot burn twice");
   level.testStates.put(pos,living);level.testSetBlockSucceeds=false;fire=CarnisWorldData.get(level).fireAdaptation;
   check(!FleshIncineration.tryBurn(level,pos,living) && CarnisWorldData.get(level).fireAdaptation==fire,"failed replacement has no burn side effects");level.testSetBlockSucceeds=true;
   level.testStates.put(pos,ModBlocks.ACID_FLESH.get().defaultBlockState());
   check(!FleshIncineration.tryBurn(level,pos,level.getBlockState(pos)),"acid flesh remains fireproof");
   var otherRoot=root.resolve("missing");var missing=new ServerLevel(new MinecraftServer(otherRoot),"overworld");
   Files.createDirectories(otherRoot.resolve("data"));Files.createFile(otherRoot.resolve("data/carnis_hive_economy_v6.initialized"));
   missing.testStates.put(pos,living);missing.testBlockEntities.put(pos,new FleshTransitionBlockEntity());
   check(!FleshIncineration.tryBurn(missing,pos,living) && missing.testSetCalls==0,"missing initialized treasury fails closed");
   System.out.println("DestructionFenceTest: PASS (actual incineration, stubbed world and fake NBT)");
  } finally {try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
