import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.*;
import com.carnis.mod.event.WaterInfectionEvents;
import com.carnis.mod.fluid.TaintedSludgeFluid;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.world.infection.VeinMutationEngine;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.event.TickEvent;
import java.nio.file.Files;
import java.util.UUID;

public final class WaterInfectionEconomyTest {
 static void check(boolean b,String message){if(!b)throw new AssertionError(message);}
 static void tick(MinecraftServer s){ WaterInfectionEvents.onServerTick(new TickEvent.ServerTickEvent(s,TickEvent.Phase.END)); }
 static BlockState solid(){var b=new BlockState();b.type=new Object();b.solid=true;return b;}
 static void sludgeTick(ServerLevel level,BlockPos pos){new TaintedSludgeFluid.Source().tick(level,pos,new net.minecraft.world.level.material.FluidState());}
 public static void main(String[] args)throws Exception {
  var root=Files.createTempDirectory("water-economy-");
  try {
   var server=new MinecraftServer(root);var level=new ServerLevel(server,"overworld");server.testLevels.add(level);
   var src=new BlockPos(0,64,0);var water=src.offset(1,0,0);
   level.testHeart=new PulsingHeartBlockEntity(new BlockPos(0,63,0));level.testPlayers.add(new ServerPlayer(src));level.testInfectionPositions.add(src);
   level.testStates.put(src,ModBlocks.LIVING_FLESH.get().defaultBlockState());level.testBlockEntities.put(src,new FleshTransitionBlockEntity());
   level.testStates.put(water,Blocks.WATER.defaultBlockState());level.testStates.put(water.below(),solid());
   var snap=WaterInfectionFence.capture(level,src);check(snap!=null,"legacy flesh accepted");
   tick(server);check(level.getBlockState(water).is(Blocks.SEAGRASS.get()),"legacy water blooms");
   tick(server);check(level.getBlockState(water).is(ModBlocks.TAINTED_SLUDGE.get()),"legacy seagrass becomes sludge");
   level.testBlockEntities.put(src,new FleshTransitionBlockEntity());check(!WaterInfectionFence.valid(level,snap),"replacement source invalidates wave");
   level.testStates.put(src,ModBlocks.OSSIFIED_FLESH.get().defaultBlockState());
   check(WaterInfectionFence.capture(level,src)!=null,"unbound ossified flesh remains a source");
   level.testStates.put(src,ModBlocks.FIREPROOF_FLESH.get().defaultBlockState());
   check(WaterInfectionFence.capture(level,src)!=null,"unbound fireproof flesh remains a source");
   level.testStates.put(src,ModBlocks.FLESH_VEINS.get().defaultBlockState());level.testBlockEntities.put(src,new FleshVeinsBlockEntity());
   check(WaterInfectionFence.capture(level,src)!=null,"unbound vein remains a source");
   level.testStates.put(src,ModBlocks.LIVING_FLESH.get().defaultBlockState());level.testBlockEntities.put(src,new FleshTransitionBlockEntity());
   var upper=water.above(); var lowerState=Blocks.TALL_SEAGRASS.defaultBlockState();var upperState=Blocks.TALL_SEAGRASS.defaultBlockState();
   upperState.testHalf=net.minecraft.world.level.block.state.properties.DoubleBlockHalf.UPPER;
   level.testStates.put(water,lowerState);level.testStates.put(upper,upperState);tick(server);
   check(level.getBlockState(water).is(ModBlocks.TAINTED_SLUDGE.get()) && level.getBlockState(upper).is(Blocks.WATER.get()),"legacy tall seagrass pair processed");
   var mob=new Mob();var seed=UUID.randomUUID();check(HiveFocusGame.infect(level,seed,mob,new BlockPos(40,64,0)),"hive");
   var data=HiveEconomyStore.attachExisting(level);var hive=data.starter(seed).plan().hive();
   var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,water.asLong(),UUID.randomUUID());
   level.testStates.put(water,Blocks.WATER.defaultBlockState());
   check(data.beginSpend(claim)==HiveSpendJournal.Result.APPLIED,"target claim");int before=level.testSetCalls;
   tick(server);check(level.testSetCalls==before && level.getBlockState(water).is(Blocks.WATER.get()),"claimed target fenced");
   check(data.settleSpend(claim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release target");
   level.testUnloaded.add(src);tick(server);check(level.testSetCalls==before,"unloaded stale index cannot start wave");level.testUnloaded.clear();
   level.testStates.put(water,lowerState);level.testStates.put(upper,upperState);
   var newSource=new FleshTransitionBlockEntity();newSource.bindEconomicIdentity(hive,UUID.randomUUID());
   level.testSetHook=()->{level.testBlockEntities.put(src,newSource);level.testSetHook=null;};
   tick(server);check(level.getBlockState(water).is(ModBlocks.TAINTED_SLUDGE.get()) && level.getBlockState(upper)==upperState,"source replacement stops follow-up pair mutation");
   level.testStates.put(water,Blocks.WATER.defaultBlockState());
   var taggedVein=new FleshVeinsBlockEntity();taggedVein.bindEconomicIdentity(hive,UUID.randomUUID());
   level.testStates.put(src,ModBlocks.FLESH_VEINS.get().defaultBlockState());level.testBlockEntities.put(src,taggedVein);
   check(WaterInfectionFence.capture(level,src)==null,"bound vein cannot create unowned water infection");
   var host=solid();level.testStates.put(src,host);level.testBlockEntities.remove(src);
   check(SeedFleshEconomy.seed(level,mob,src,host),"paid tissue");long budget=data.available(hive);before=level.testSetCalls;
   tick(server);check(level.testSetCalls==before && level.getBlockState(water).is(Blocks.WATER.get()) && data.available(hive)==budget,"paid tissue cannot create unowned sludge or seagrass");
   var corrupt=new FleshTransitionBlockEntity();var broken=new net.minecraft.nbt.CompoundTag();broken.putUUID("carnis:economy_hive",hive);corrupt.loadForTest(broken);level.testBlockEntities.put(src,corrupt);
   check(WaterInfectionFence.capture(level,src)==null,"partial identity denied");
   var badRoot=root.resolve("unreadable");var bad=new ServerLevel(new MinecraftServer(badRoot),"overworld");
   bad.testStates.put(src,ModBlocks.LIVING_FLESH.get().defaultBlockState());bad.testBlockEntities.put(src,new FleshTransitionBlockEntity());
   Files.createDirectories(badRoot.resolve("data"));Files.createFile(badRoot.resolve("data/carnis_hive_economy_v6.initialized"));
   check(WaterInfectionFence.capture(bad,src)==null,"missing initialized ledger denies water source");
   var ss=new BlockPos(20,64,0);var w=ss.offset(1,0,0);
   level.testStates.put(ss,ModBlocks.TAINTED_SLUDGE.get().defaultBlockState());level.testStates.put(w,Blocks.WATER.defaultBlockState());level.testTime=0;
   sludgeTick(level,ss);check(level.getBlockState(w).is(ModBlocks.TAINTED_SLUDGE.get()) && level.testSuperFluidTicks==1,"legacy sludge wave and superclass tick remain");
   var otherWater=ss.offset(-1,0,0);level.testStates.put(otherWater,Blocks.WATER.defaultBlockState());level.testStates.put(w,Blocks.WATER.defaultBlockState());
   level.testSetHook=()->{level.testStates.put(ss,new BlockState());level.testSetHook=null;};
   sludgeTick(level,ss);check(level.getBlockState(otherWater).is(ModBlocks.TAINTED_SLUDGE.get()) && level.getBlockState(w).is(Blocks.WATER.get()),"replaced sludge source stops later wave cells");
   level.testStates.put(ss,ModBlocks.TAINTED_SLUDGE.get().defaultBlockState());level.testStates.remove(otherWater);
   level.testStates.put(w,Blocks.WATER.defaultBlockState());var waterClaim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,w.asLong(),UUID.randomUUID());
   check(data.beginSpend(waterClaim)==HiveSpendJournal.Result.APPLIED,"sludge target claim");before=level.testSetCalls;int infect=VeinMutationEngine.infectCalls;
   sludgeTick(level,ss);check(level.testSetCalls==before && VeinMutationEngine.infectCalls==infect,"claimed water stops explicit wave and host conversions");
   check(level.testSuperFluidTicks==3,"ordinary fluid tick remains outside explicit fence");
   check(data.settleSpend(waterClaim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release sludge claim");
   var lava=ss.offset(0,0,1);level.testStates.put(lava,Blocks.LAVA.defaultBlockState());
   var sourceClaim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,ss.asLong(),UUID.randomUUID());
   check(data.beginSpend(sourceClaim)==HiveSpendJournal.Result.APPLIED,"sludge source claim");before=level.testSetCalls;sludgeTick(level,ss);
   check(level.testSetCalls==before && level.getBlockState(ss).is(ModBlocks.TAINTED_SLUDGE.get()),"claimed sludge does not react with lava");
   check(data.settleSpend(sourceClaim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release source");sludgeTick(level,ss);
   check(level.getBlockState(ss).is(ModBlocks.CHARRED_FLESH.get()),"unclaimed lava reaction preserved");
   System.out.println("WaterInfectionEconomyTest: PASS (actual event and explicit sludge interactions; stubbed fluids and world)");
  }finally{try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
