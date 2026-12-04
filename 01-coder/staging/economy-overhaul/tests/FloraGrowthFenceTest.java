import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;

public final class FloraGrowthFenceTest {
 static void check(boolean b,String message){if(!b)throw new AssertionError(message);}
 public static void main(String[] args)throws Exception {
  var root=Files.createTempDirectory("flora-fence-");
  try {
   var l=new ServerLevel(new MinecraftServer(root),"overworld"); var pos=new BlockPos(4,64,0);var target=pos.offset(0,1,0);
   l.testStates.put(pos,ModBlocks.LIVING_FLESH.get().defaultBlockState());l.testBlockEntities.put(pos,new FleshTransitionBlockEntity());
   check(FloraGrowthFence.legacyAllowed(l,pos,target),"unbound living tissue without ledger allowed");
   check(!FloraGrowthFence.legacyAllowed(l,pos,target.offset(1,0,0)),"only directly above");
   l.testUnloaded.add(target);check(!FloraGrowthFence.legacyAllowed(l,pos,target),"unloaded target denied");l.testUnloaded.clear();
   l.testStates.put(target,ModBlocks.LIVING_FLESH.get().defaultBlockState());check(!FloraGrowthFence.legacyAllowed(l,pos,target),"occupied target denied");l.testStates.remove(target);
   l.testBlockEntities.put(target,new Object());check(!FloraGrowthFence.legacyAllowed(l,pos,target),"air with block entity denied");l.testBlockEntities.remove(target);
   l.testBlockEntities.remove(pos);check(!FloraGrowthFence.legacyAllowed(l,pos,target),"missing source BE denied");
   l.testBlockEntities.put(pos,new FleshTransitionBlockEntity());
   var owner=new Mob();var origin=UUID.randomUUID();check(HiveFocusGame.infect(l,origin,owner,new BlockPos(0,64,0)),"register hive");
   var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(origin).plan().hive();
   check(FloraGrowthFence.legacyAllowed(l,pos,target),"unbound source and initialized ledger");
   var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,target.asLong(),UUID.randomUUID());
   check(data.beginSpend(claim)==HiveSpendJournal.Result.APPLIED && !FloraGrowthFence.legacyAllowed(l,pos,target),"held target denied");
   check(data.settleSpend(claim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED && FloraGrowthFence.legacyAllowed(l,pos,target),"target released");
   var sourceClaim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,pos.asLong(),UUID.randomUUID());
   check(data.beginSpend(sourceClaim)==HiveSpendJournal.Result.APPLIED && !FloraGrowthFence.legacyAllowed(l,pos,target),"held source denied");
   check(data.settleSpend(sourceClaim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"source released");
   check(data.credit(hive,500),"promotion funds");
   UUID parentId=UUID.randomUUID();var heart=pos.offset(20,0,0);
   check(data.bindBlock(heart.asLong(),parentId,hive,HiveOwnership.BlockKind.HEART),"promotion parent");
   var promotion=new HivePromotionJournal.Plan(UUID.randomUUID(),hive,heart.asLong(),parentId,target.asLong(),UUID.randomUUID(),
           target.offset(2,0,0).asLong(),UUID.randomUUID(),UUID.randomUUID(),200);
   check(data.beginPromotion(promotion)==HivePromotionJournal.Result.APPLIED && !FloraGrowthFence.legacyAllowed(l,pos,target),"promotion target claim denied");
   check(data.abortPromotion(promotion.tx(),HivePromotionJournal.Evidence.ORIGINAL_ONLY)==HivePromotionJournal.Result.APPLIED && FloraGrowthFence.legacyAllowed(l,pos,target),"promotion claim released");
   var bad=new FleshTransitionBlockEntity();var tag=new net.minecraft.nbt.CompoundTag();tag.putUUID("carnis:economy_hive",hive);bad.loadForTest(tag);
   l.testBlockEntities.put(pos,bad);check(!FloraGrowthFence.legacyAllowed(l,pos,target),"corrupt source denied");
   var old=new BlockState();old.type=new Object();l.testStates.put(pos,old);l.testBlockEntities.remove(pos);
   l.testSetHook=()->check(!FloraGrowthFence.legacyAllowed(l,pos,target),"fresh unbound output fenced during seed callback");
   check(SeedFleshEconomy.seed(l,owner,pos,old),"paid flesh");l.testSetHook=null;
   check(!FloraGrowthFence.legacyAllowed(l,pos,target),"owned flesh cannot generate unbound flora");
   l.testStates.put(pos,ModBlocks.OSSIFIED_FLESH.get().defaultBlockState());
   check(!FloraGrowthFence.legacyAllowed(l,pos,target),"non-living source denied");
   var emptyRoot=root.resolve("missing");var missing=new ServerLevel(new MinecraftServer(emptyRoot),"overworld");
   missing.testStates.put(pos,ModBlocks.LIVING_FLESH.get().defaultBlockState());missing.testBlockEntities.put(pos,new FleshTransitionBlockEntity());
   Files.createDirectories(emptyRoot.resolve("data"));Files.createFile(emptyRoot.resolve("data/carnis_hive_economy_v6.initialized"));
   check(!FloraGrowthFence.legacyAllowed(missing,pos,target),"missing initialized ledger fails closed");
   System.out.println("FloraGrowthFenceTest: PASS (stubbed world, fake NBT and disk)");
  } finally {try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
