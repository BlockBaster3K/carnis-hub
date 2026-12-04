import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.world.CarnisWorldData;
import com.carnis.mod.world.infection.FleshFeeding;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.BushBlock;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;

public final class FleshFeedingSafetyTest {
 static final class Rng implements RandomSource {
  public int nextInt(int bound){return 0;} public float nextFloat(){return 0;}
 }
 static void check(boolean ok,String msg){if(!ok)throw new AssertionError(msg);}
 static BlockState plant(boolean water){var s=new BlockState();s.type=new BushBlock();s.testWaterlogged=water;return s;}
 static final class Fixture {
  final ServerLevel level; final BlockPos source=new BlockPos(0,64,0), t1=source.offset(-2,-1,-2),t2=source.offset(-1,-1,-2),t3=source.offset(0,-1,-2);
  final CarnisWorldData funds;
  Fixture(ServerLevel l){level=l;funds=CarnisWorldData.get(l);level.testHeart=new PulsingHeartBlockEntity(source);}
  void reset(){level.testStates.clear();level.testBlockEntities.clear();level.testUnloaded.clear();level.testSetHook=null;level.testSetBlockSucceeds=true;level.testSetThrowsAfter=false;level.testBorder.allowed=true;
   level.testStates.put(source,ModBlocks.LIVING_FLESH.get().defaultBlockState());level.testBlockEntities.put(source,new FleshTransitionBlockEntity());
   level.testStates.put(t1,Blocks.GRASS_BLOCK.defaultBlockState());level.testStates.put(t2,Blocks.MYCELIUM.defaultBlockState());}
  void run(){FleshFeeding.feedFromFlesh(level,source,new Rng());}
 }
 public static void main(String[]args)throws Exception{
  var root=Files.createTempDirectory("flesh-feeding-");int oldStrength=CarnisConfig.SERVER.growthSuppressionStrength.value;
  try{
   CarnisConfig.SERVER.growthSuppressionStrength.value=100;
   var f=new Fixture(new ServerLevel(new MinecraftServer(root),"overworld"));f.reset();
   f.level.testStates.put(f.t3,plant(true));f.run();
   check(f.level.getBlockState(f.t1).is(Blocks.DIRT) && f.level.getBlockState(f.t2).is(Blocks.DIRT)
      && f.level.getBlockState(f.t3).is(Blocks.WATER) && f.funds.biomass==4,"legacy turf and underwater bush paid individually");
   f.reset();f.level.testStates.put(f.source,new BlockState());f.level.testBlockEntities.remove(f.source);f.run();
   check(f.funds.biomass==4 && f.level.getBlockState(f.t1).is(Blocks.GRASS_BLOCK),"stale random tick on non-flesh denied");
   f.reset();var bound=new FleshTransitionBlockEntity();bound.bindEconomicIdentity(UUID.randomUUID(),UUID.randomUUID());f.level.testBlockEntities.put(f.source,bound);f.run();
   check(f.funds.biomass==4 && f.level.getBlockState(f.t1).is(Blocks.GRASS_BLOCK),"paid source cannot credit dimension");
   f.reset();f.level.testSetHook=()->{f.level.testBlockEntities.put(f.source,new FleshTransitionBlockEntity());f.level.testSetHook=null;};f.run();
   check(f.level.getBlockState(f.t1).is(Blocks.DIRT) && f.level.getBlockState(f.t2).is(Blocks.MYCELIUM) && f.funds.biomass==4,"same-identity source replacement callback stops and no uncertain credit");
   f.reset();int[] steps={0};f.level.testSetHook=()->{if(++steps[0]==2){f.level.testBlockEntities.put(f.source,new FleshTransitionBlockEntity());f.level.testSetHook=null;}};f.run();
   check(f.funds.biomass==5 && f.level.getBlockState(f.t1).is(Blocks.DIRT) && f.level.getBlockState(f.t2).is(Blocks.DIRT),"earlier verified conversion keeps its credit when later callback changes source");
   f.funds.biomass=4;f.reset();f.level.testSetHook=()->{f.level.testHeart=null;f.level.testSetHook=null;};f.run();
   check(f.funds.biomass==4 && f.level.getBlockState(f.t2).is(Blocks.MYCELIUM),"lost heart after mutation stops and does not credit uncertain result");f.level.testHeart=new PulsingHeartBlockEntity(f.source);
   f.reset();var replacement=new BlockState();replacement.type=new Object();f.level.testSetHook=()->{f.level.testStates.put(f.t1,replacement);f.level.testSetHook=null;};f.run();
   check(f.level.getBlockState(f.t1)==replacement && f.level.getBlockState(f.t2).is(Blocks.MYCELIUM) && f.funds.biomass==4,"target replacement callback not credited or overwritten");
   f.reset();f.level.testSetBlockSucceeds=false;f.run();check(f.funds.biomass==4 && f.level.getBlockState(f.t1).is(Blocks.GRASS_BLOCK),"set rejection not credited");
   f.reset();f.level.testSetThrowsAfter=true;f.run();check(f.funds.biomass==4 && f.level.getBlockState(f.t1).is(Blocks.DIRT) && f.level.getBlockState(f.t2).is(Blocks.MYCELIUM),"exception after mutation stops without credit");
   f.reset();var blockEntityTarget=plant(false);blockEntityTarget.testHasBlockEntity=true;f.level.testStates.put(f.t1,blockEntityTarget);f.level.testStates.remove(f.t2);f.run();
   check(f.funds.biomass==4 && f.level.getBlockState(f.t1)==blockEntityTarget,"unknown target BE never replaced");
   f.reset();f.level.testBorder.allowed=false;f.run();check(f.funds.biomass==4 && f.level.getBlockState(f.t1).is(Blocks.GRASS_BLOCK),"world border enforced");
   f.reset();var killer=new Mob();var seed=UUID.randomUUID();check(HiveFocusGame.infect(f.level,seed,killer,new BlockPos(50,64,0)),"hive");
   var data=HiveEconomyStore.attachExisting(f.level);var hive=data.starter(seed).plan().hive();
   var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,f.t1.above().asLong(),UUID.randomUUID());
   check(data.beginSpend(claim)==HiveSpendJournal.Result.APPLIED,"neighbor claim");f.level.testStates.remove(f.t2);f.run();
   check(f.funds.biomass==4 && f.level.getBlockState(f.t1).is(Blocks.GRASS_BLOCK),"adjacent claim prevents replacement");
   check(data.settleSpend(claim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release neighbor");
   f.reset();var targetId=UUID.randomUUID();check(data.bindBlock(f.t1.asLong(),targetId,hive,HiveOwnership.BlockKind.ORGAN),"target index");f.level.testStates.remove(f.t2);f.run();
   check(f.funds.biomass==4 && f.level.getBlockState(f.t1).is(Blocks.GRASS_BLOCK),"indexed target denied");check(data.removeBlock(f.t1.asLong(),targetId),"clear index");
   f.reset();var late=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,f.t1.asLong(),UUID.randomUUID());
   f.level.testSetHook=()->{check(data.beginSpend(late)==HiveSpendJournal.Result.APPLIED,"late claim");f.level.testSetHook=null;};f.run();
   check(f.funds.biomass==4 && f.level.getBlockState(f.t1).is(Blocks.DIRT) && f.level.getBlockState(f.t2).is(Blocks.MYCELIUM),"late claim stops without credit");
   check(data.settleSpend(late.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release late claim");
   var badRoot=root.resolve("unreadable");var bad=new Fixture(new ServerLevel(new MinecraftServer(badRoot),"overworld"));bad.reset();
   Files.createDirectories(badRoot.resolve("data"));Files.createFile(badRoot.resolve("data/carnis_hive_economy_v6.initialized"));bad.run();
   check(bad.funds.biomass==0 && bad.level.getBlockState(bad.t1).is(Blocks.GRASS_BLOCK),"unreadable initialized ledger denies legacy");
   System.out.println("FleshFeedingSafetyTest: PASS (actual feeding and fences; stubbed world and simulated callbacks)");
  } finally{CarnisConfig.SERVER.growthSuppressionStrength.value=oldStrength;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception ex){throw new RuntimeException(ex);}});}}
 }
}
