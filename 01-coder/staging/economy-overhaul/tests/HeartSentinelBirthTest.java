import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;

public final class HeartSentinelBirthTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 public static void main(String[]args)throws Exception{
  var root=Files.createTempDirectory("heart-sentinel-");
  try{
   var l=new ServerLevel(new MinecraftServer(root),"overworld");var hp=new BlockPos(0,64,0);var heart=new PulsingHeartBlockEntity(hp);
   l.testStates.put(hp,ModBlocks.PULSING_HEART.get().defaultBlockState());l.testBlockEntities.put(hp,heart);
   check(HiveHeartExperiment.activate(l,hp).startsWith("OK "),"heart");var data=HiveEconomyStore.attachExisting(l);var hive=heart.economicHiveId();
   var support=new BlockPos(8,64,0);var target=support.above();var tissue=ModBlocks.LIVING_FLESH.get().defaultBlockState();l.testStates.put(support,tissue);
   l.testBlockEntities.put(support,new com.carnis.mod.block.entity.FleshTransitionBlockEntity());
   var guard=new Mob();l.testNoCollision=false;
   check(HeartSentinelBirth.attempt(l,target,guard)==HeartBirthEconomy.Outcome.REJECTED && l.testSpawns==0 && l.getBlockState(support)==tissue,"blocked no mutation");
   l.testNoCollision=true;l.testUnloaded.add(target);
   check(HeartSentinelBirth.attempt(l,target,guard)==HeartBirthEconomy.Outcome.REJECTED && l.testSpawns==0,"unloaded no insertion");l.testUnloaded.clear();
   var outcome=HeartBirthEconomy.spawn(l,heart,target,guard,HiveSpendJournal.Action.SENTINEL,120,()->{
    l.testNoCollision=false;return HeartSentinelBirth.attempt(l,target,guard);
   });
   check(outcome==HeartBirthEconomy.Outcome.REJECTED && data.held(hive)==0 && data.available(hive)==150 && data.entity(guard.getUUID())==null
       && l.testSetCalls==0 && l.getBlockState(support)==tissue,"collision after hold refunds without block mutation");
   l.testNoCollision=true;var accepted=new Mob();
   outcome=HeartBirthEconomy.spawn(l,heart,target,accepted,HiveSpendJournal.Action.SENTINEL,120,()->HeartSentinelBirth.attempt(l,target,accepted));
   check(outcome==HeartBirthEconomy.Outcome.SPAWNED && data.held(hive)==0 && data.available(hive)==30 && l.testSpawns==1,"clear birth charged");
   check(data.credit(hive,120),"fund fault");var failed=new Mob();l.testSpawnThrowsAfter=true;
   try {HeartBirthEconomy.spawn(l,heart,target,failed,HiveSpendJournal.Action.SENTINEL,120,()->HeartSentinelBirth.attempt(l,target,failed));throw new AssertionError("insertion exception hidden");}
   catch(IllegalStateException expected){} l.testSpawnThrowsAfter=false;
   check(data.held(hive)==120 && data.hasPendingSpend(hive,HiveSpendJournal.Action.SENTINEL),"insertion exception retains hold");
   var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));check(disk.held(hive)==120,"unknown hold durable");
   System.out.println("HeartSentinelBirthTest: PASS (actual helper/accounting; stubbed collision, insertion and world)");
  }finally{NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
