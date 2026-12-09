import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.*;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.world.HiveRemainsSettlement;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;

public final class ManualHiveBootstrapTest {
 static void check(boolean ok,String s){if(!ok)throw new AssertionError(s);}
 static Mob spawn(ServerLevel l,BlockPos p){var m=new Mob();m.testLevel=l;m.testPos=p;l.testEntities.put(m.getUUID(),m);m.getPersistentData().putBoolean(ManualHiveBootstrap.PENDING,true);return m;}
 static PulsingHeartBlockEntity place(ServerLevel l,BlockPos p){var h=new PulsingHeartBlockEntity(p);l.testBlockEntities.put(p,h);l.testStates.put(p,ModBlocks.PULSING_HEART.get().defaultBlockState());return h;}
 public static void main(String[] args)throws Exception {
  var root=Files.createTempDirectory("manual-hive-");
  try {
   var server=new MinecraftServer(root); var level=new ServerLevel(server,"main");
   var tendril=spawn(level,new BlockPos(0,64,0)); var host=new Mob();host.testLevel=level;level.testEntities.put(host.getUUID(),host);
   check(!TendrilInoculation.begin(level,tendril,host,()->host.getPersistentData().putBoolean("infected",true),()->true),"pending cannot use free legacy inoculation");
   check(ManualHiveBootstrap.tendril(level,tendril),"independent manual tendril");
   var data=HiveEconomyStore.attachExisting(level);var hive=HiveFocusGame.memberHive(level,tendril);
   check(hive!=null && data.available(hive)==150 && data.reserve(hive)==0 && data.starter(tendril.getUUID())!=null,"one starter grant and member index");
   check(!ManualHiveBootstrap.tendril(level,tendril) && data.available(hive)==150,"no repeat grant");
   check(TendrilInoculation.begin(level,tendril,host,()->host.getPersistentData().putBoolean("infected",true),()->host.getPersistentData().getBoolean("infected"))
       && hive.equals(HiveFocusGame.memberHive(level,host)),"real inoculation binds host");
   var child=new Mob();child.testLevel=level;level.testEntities.put(child.getUUID(),child);
   check(HiveFocusGame.inherit(level,host,child) && hive.equals(HiveFocusGame.memberHive(level,child)),"conversion inherits hive");
   var remainsPos=new BlockPos(4,64,0);var remains=new BiomassRemainsBlockEntity();remains.prey=UUID.randomUUID();remains.size=PreyYieldPolicy.Size.NORMAL;
   level.testStates.put(remainsPos,ModBlocks.BIOMASS_REMAINS.get().defaultBlockState());level.testBlockEntities.put(remainsPos,remains);
   check(HiveRemainsSettlement.consume(level,child,remainsPos) && data.available(hive)>150,"feeding pays actual hive");
   long balance=data.available(hive);var heart=place(level,new BlockPos(8,65,0));var source=UUID.randomUUID();
   // No heart nearby yet: a manually placed heart starts its own hive, even if an unrelated focus exists.
   check(ManualHiveBootstrap.heart(level,heart,source),"manual independent heart");var heartHive=heart.economicHiveId();
   check(!heartHive.equals(hive) && data.available(heartHive)==150 && data.reserve(heartHive)==100 && data.available(hive)==balance,"new heart grant and isolation");
   check(ManualHiveBootstrap.heart(level,heart,source) && data.available(heartHive)==150,"heart registration retry idempotent");
   var shared=spawn(level,new BlockPos(10,65,0));check(ManualHiveBootstrap.tendril(level,shared) && heartHive.equals(HiveFocusGame.memberHive(level,shared)),"single confirmed heart adopted");
   check(data.available(heartHive)==150 && data.starter(shared.getUUID())==null,"adoption no grant");
   var second=place(level,new BlockPos(12,65,0));check(ManualHiveBootstrap.heart(level,second,UUID.randomUUID()) && heartHive.equals(second.economicHiveId()),"manual heart adopts single heart");
   var ambiguous=spawn(level,new BlockPos(11,65,0));check(!ManualHiveBootstrap.tendril(level,ambiguous) && ambiguous.getPersistentData().getBoolean(ManualHiveBootstrap.PENDING),"two hearts defer without grant even same hive");
   check(data.starter(ambiguous.getUUID())==null,"ambiguous never grants");
   var distant=spawn(level,new BlockPos(100,65,0));level.testUnloadedChunks.add("5,0");
   check(!ManualHiveBootstrap.tendril(level,distant) && data.starter(distant.getUUID())==null,"unloaded search area defers");level.testUnloadedChunks.clear();
   check(ManualHiveBootstrap.tendril(level,distant) && !heartHive.equals(HiveFocusGame.memberHive(level,distant)),"distant independent hive");
   place(level,new BlockPos(150,65,0));var nearby=spawn(level,new BlockPos(151,65,0));
   check(!ManualHiveBootstrap.tendril(level,nearby) && data.starter(nearby.getUUID())==null,"unconfirmed legacy heart defers");
   var badBlockWorld=new ServerLevel(server,"badblock");var badPos=new BlockPos(0,65,0);var badHeart=place(badBlockWorld,badPos);
   badBlockWorld.testStates.put(badPos,new net.minecraft.world.level.block.state.BlockState());var badSource=UUID.randomUUID();
   check(!ManualHiveBootstrap.heart(badBlockWorld,badHeart,badSource) && HiveEconomyStore.attachIfInitialized(badBlockWorld)==null,"stale block entity cannot create grant");
   var heldWorld=new ServerLevel(server,"held-heart");var heldData=HiveEconomyStore.openOrInitializeNewWorld(heldWorld);
   var heldTendril=spawn(heldWorld,new BlockPos(70,65,0));check(ManualHiveBootstrap.tendril(heldWorld,heldTendril),"held test account");
   var heldHive=HiveFocusGame.memberHive(heldWorld,heldTendril);var heldPos=new BlockPos(0,65,0);var heldHeart=place(heldWorld,heldPos);
   var tx=UUID.randomUUID();check(heldData.prepareSpendDurably(new HiveSpendJournal.Plan(tx,heldHive,HiveSpendJournal.Action.SEED_BUFFER,5,heldPos.asLong(),UUID.randomUUID()))==HiveSpendJournal.Result.APPLIED,"held target");
   var heldSource=UUID.randomUUID();check(!ManualHiveBootstrap.heart(heldWorld,heldHeart,heldSource) && heldData.starter(heldSource)==null,"manual heart cannot cross pending spend");
   var cross=new ServerLevel(server,"cross"); var ca=place(cross,new BlockPos(0,65,0)); var cb=place(cross,new BlockPos(50,65,0));
   check(ManualHiveBootstrap.heart(cross,ca,UUID.randomUUID()) && ManualHiveBootstrap.heart(cross,cb,UUID.randomUUID()) && !ca.economicHiveId().equals(cb.economicHiveId()),"separate distant hives");
   var middle=spawn(cross,new BlockPos(25,65,0));check(!ManualHiveBootstrap.tendril(cross,middle),"two distinct hives are ambiguous");
   var middleHeart=place(cross,new BlockPos(25,65,1));check(!ManualHiveBootstrap.heart(cross,middleHeart,UUID.randomUUID()),"ambiguous player heart deferred");
   check(ManualHiveBootstrap.claimStar(level,heart),"durable one-time star claim");
   check(!ManualHiveBootstrap.claimStar(level,heart),"no second star claim");
   var disk=HiveEconomyData.openExisting(root.resolve("main/data/carnis_hive_economy_v6.dat"));
   check(disk.available(heartHive)==150 && disk.reserve(heartHive)==100 && disk.entity(shared.getUUID()).hive().equals(heartHive)
       && !disk.claimManualStarDurably(heartHive,heart.getBlockPos().asLong(),heart.economicInstanceId()),"account, members and star claim survive reload");
   var writeFail=new ServerLevel(server,"writefail"); var denied=spawn(writeFail,new BlockPos(0,64,0));
   HiveEconomyStore.openOrInitializeNewWorld(writeFail);net.minecraft.nbt.NbtIo.failWrites=true;
   try {check(!ManualHiveBootstrap.tendril(writeFail,denied) && denied.getPersistentData().getBoolean(ManualHiveBootstrap.PENDING),"write failure stays fenced");}
   finally {net.minecraft.nbt.NbtIo.failWrites=false;}
   System.out.println("ManualHiveBootstrapTest: PASS (actual binding, inoculation, feeding and durable journal; simulated world/NBT)");
  } finally {net.minecraft.nbt.NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
