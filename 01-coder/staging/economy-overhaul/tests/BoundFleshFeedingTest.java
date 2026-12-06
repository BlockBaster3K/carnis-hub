import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.economy.*;
import com.carnis.mod.world.CarnisWorldData;
import com.carnis.mod.world.infection.FleshFeeding;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.BushBlock;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.*;
import java.util.UUID;

public final class BoundFleshFeedingTest {
 static final class Rng implements RandomSource { public int nextInt(int n){return 0;} public float nextFloat(){return 0;} }
 static void check(boolean b,String s){if(!b)throw new AssertionError(s);}
 static final class F {
  final Path root; final ServerLevel l; final BlockPos source=new BlockPos(0,64,0), a=source.offset(-2,-1,-2), b=source.offset(-1,-1,-2), c=source.offset(0,-1,-2);
  final HiveEconomyData data; final UUID hive;
  F(Path root)throws Exception {
   this.root=root; l=new ServerLevel(new MinecraftServer(root),"overworld"); l.testHeart=new PulsingHeartBlockEntity(new BlockPos(20,64,0));
   var mob=new Mob();UUID seed=UUID.randomUUID();check(HiveFocusGame.infect(l,seed,mob,new BlockPos(40,64,0)),"create hive");
   data=HiveEconomyStore.attachExisting(l);hive=data.starter(seed).plan().hive();
   var ground=new BlockState();ground.type=new Object();ground.solid=true;l.testStates.put(source,ground);
   check(SeedFleshEconomy.seed(l,mob,source,ground),"confirmed flesh");
  }
  void vegetation(){l.testStates.put(a,Blocks.GRASS_BLOCK.defaultBlockState());l.testStates.put(b,Blocks.MYCELIUM.defaultBlockState());var plant=new BlockState();plant.type=new BushBlock();l.testStates.put(c,plant);}
  void run(){FleshFeeding.feedFromFlesh(l,source,new Rng());}
 }
 public static void main(String[] args)throws Exception {
  Path root=Files.createTempDirectory("bound-vegetation-");int strength=CarnisConfig.SERVER.growthSuppressionStrength.value;
  try {
   CarnisConfig.SERVER.growthSuppressionStrength.value=100;
   var f=new F(root.resolve("normal"));f.vegetation();
   UUID held=UUID.randomUUID();check(f.data.tryReserve(f.hive,held,45,TreasuryLedger.Priority.GROWTH),"balance at reserve");
   f.run();check(f.l.getBlockState(f.a).is(Blocks.DIRT)&&f.l.getBlockState(f.b).is(Blocks.DIRT)&&f.l.getBlockState(f.c).isAir(),"grass and plant replaced");
   check(f.data.available(f.hive)==104 && f.data.held(f.hive)==45,"only hive credited 1+1+2 even at reserve");
   check(CarnisWorldData.get(f.l).biomass==0,"legacy fund not credited");
   var disk=HiveEconomyData.openExisting(f.root.resolve("data/carnis_hive_economy_v6.dat"));
   check(disk.available(f.hive)==104 && disk.held(f.hive)==45,"hive credit persisted");
   f.vegetation();f.run();check(f.data.available(f.hive)==108,"newly regrown plants can be consumed again");
   var changed=new F(root.resolve("changed"));changed.vegetation();long before=changed.data.available(changed.hive);
   changed.l.testSetHook=()->{changed.l.testBlockEntities.put(changed.source,new FleshTransitionBlockEntity());changed.l.testSetHook=null;};changed.run();
   check(changed.data.available(changed.hive)==before && changed.l.getBlockState(changed.b).is(Blocks.MYCELIUM),"source replacement prevents uncertain credit and stops loop");
   var target=new F(root.resolve("target"));target.vegetation();long targetBefore=target.data.available(target.hive);
   target.l.testSetHook=()->{target.l.testStates.put(target.a,new BlockState());target.l.testSetHook=null;};target.run();
   check(target.data.available(target.hive)==targetBefore && target.l.getBlockState(target.b).is(Blocks.MYCELIUM),"changed target no credit");
   var claim=new F(root.resolve("claim"));claim.vegetation();long claimBefore=claim.data.available(claim.hive);
   var plan=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),claim.hive,HiveSpendJournal.Action.INFECT_BLOCK,claim.a.asLong(),UUID.randomUUID());
   check(claim.data.beginSpend(plan)==HiveSpendJournal.Result.APPLIED,"claim target");claim.l.testStates.remove(claim.b);claim.l.testStates.remove(claim.c);claim.run();
   check(claim.data.available(claim.hive)==claimBefore-5 && claim.l.getBlockState(claim.a).is(Blocks.GRASS_BLOCK),"claimed target not consumed");
   var nested=new F(root.resolve("nested"));nested.vegetation();nested.l.testStates.remove(nested.b);nested.l.testStates.remove(nested.c);
   long nestedBefore=nested.data.available(nested.hive);
   nested.l.testSetHook=()->{nested.l.testSetHook=null;nested.l.testStates.put(nested.a,Blocks.GRASS_BLOCK.defaultBlockState());nested.run();};
   nested.run();check(nested.data.available(nested.hive)==nestedBefore && nested.l.getBlockState(nested.a).is(Blocks.GRASS_BLOCK),"callback re-entry cannot harvest same target or credit uncertain outer action");
   var failed=new F(root.resolve("failed"));failed.vegetation();NbtIo.failWrites=true;failed.run();NbtIo.failWrites=false;
   check(failed.data.isWriteFailed() && failed.l.getBlockState(failed.a).is(Blocks.DIRT) && failed.l.getBlockState(failed.b).is(Blocks.MYCELIUM),"write error quarantines after first uncertain credit");
   failed.run();check(failed.l.getBlockState(failed.b).is(Blocks.MYCELIUM),"no further mutation on quarantined ledger");
   System.out.println("BoundFleshFeedingTest: PASS (stubbed world and fake NBT; not crash atomic)");
  } finally { NbtIo.failWrites=false;CarnisConfig.SERVER.growthSuppressionStrength.value=strength;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});} }
 }
}
