import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.world.infection.HeartBirthInfection;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.Blocks;
import java.nio.file.*;
import java.util.*;
public class HeartBirthInfectionTest {
 static void check(boolean x,String msg){if(!x)throw new AssertionError(msg);}
 public static void main(String[] args)throws Exception {
  Path root=Files.createTempDirectory("heart-star-");
  try {
   var l=new ServerLevel(new MinecraftServer(root),"world"); var mob=new Mob(); var id=UUID.randomUUID();
   var heartPos=new BlockPos(8,65,8); var heart=new PulsingHeartBlockEntity(heartPos);
   for(int x=-4;x<=4;x++)for(int z=-4;z<=4;z++){var state=Blocks.DIRT.defaultBlockState();state.solid=true;l.testStates.put(heartPos.offset(x,-1,z),state);}
   check(HiveFocusGame.infect(l,id,mob,new BlockPos(0,64,0)),"focus"); var data=HiveEconomyStore.attachExisting(l); var hive=data.starter(id).plan().hive();
   l.testBlockEntities.put(heartPos,heart); l.testStates.put(heartPos,ModBlocks.PULSING_HEART.get().defaultBlockState());
   HeartBirthInfection.apply(l,heart);check(l.testSetCalls==0,"unbound heart no effect");
   check(HiveFocusGame.mature(l,mob,heart),"mature"); long balance=data.available(hive);
   HeartBirthInfection.apply(l,heart);int count=0;
   for(int x=-4;x<=4;x++)for(int z=-4;z<=4;z++) {
    var p=heartPos.offset(x,-1,z); boolean star=Math.max(Math.abs(x),Math.abs(z))<=3 && (x!=0||z!=0) && (x==0||z==0||Math.abs(x)==Math.abs(z));
    check(star == hive.equals(SeedFleshEconomy.owner(l,p)),"star and ownership at " + p);
    if(star)count++;
   }
   check(count==24 && data.available(hive)==balance,"24 free living flesh blocks");int calls=l.testSetCalls;
   HeartBirthInfection.apply(l,heart);check(l.testSetCalls==calls,"repeat is idempotent on existing buffers");
   var disk=HiveEconomyData.openExisting(root.resolve("world/data/carnis_hive_economy_v6.dat"));
   check(disk.spendEntries().stream().filter(e->e.plan().action()==HiveSpendJournal.Action.HEART_SEED_FLESH && e.state()==HiveSpendJournal.State.COMMITTED).count()==24,"durable receipts");
   var invalid=heartPos.offset(4,-1,0);
   try {new HiveSpendJournal.Plan(UUID.randomUUID(),hive,HiveSpendJournal.Action.HEART_SEED_FLESH,0,invalid.asLong(),UUID.randomUUID(),heartPos.asLong(),heart.economicInstanceId());throw new AssertionError("radius unchecked");}catch(IllegalArgumentException expected){}
   var good=heartPos.offset(1,-1,0);var forged=UUID.randomUUID();
   try {new HiveSpendJournal.Plan(forged,hive,HiveSpendJournal.Action.HEART_SEED_FLESH,0,good.asLong(),UUID.randomUUID(),heartPos.asLong(),heart.economicInstanceId());throw new AssertionError("forged instance unchecked");}catch(IllegalArgumentException expected){}
   check(data.spendEntries().stream().filter(e->e.plan().action()==HiveSpendJournal.Action.HEART_SEED_FLESH).allMatch(e->e.plan().cost()==0 && e.plan().transaction().equals(e.plan().targetInstance())),"free star identity and cost");
   var l2=new ServerLevel(new MinecraftServer(root),"safety");var m2=new Mob();var id2=UUID.randomUUID();
   check(HiveFocusGame.infect(l2,id2,m2,new BlockPos(0,64,0)),"second focus");
   var h2pos=new BlockPos(8,65,8);var h2=new PulsingHeartBlockEntity(h2pos);
   l2.testBlockEntities.put(h2pos,h2);l2.testStates.put(h2pos,ModBlocks.PULSING_HEART.get().defaultBlockState());
   check(HiveFocusGame.mature(l2,m2,h2),"second mature");var d2=HiveEconomyStore.attachExisting(l2);var h2hive=h2.economicHiveId();
   var blocked=h2pos.offset(1,-1,0);var unloaded=h2pos.offset(2,-1,0);var failed=h2pos.offset(3,-1,0);
   for(var p:List.of(blocked,unloaded,failed)){var st=Blocks.DIRT.defaultBlockState();st.solid=true;l2.testStates.put(p,st);}
   UUID tx=UUID.randomUUID(); var held=new HiveSpendJournal.Plan(tx,h2hive,HiveSpendJournal.Action.SEED_BUFFER,5,blocked.asLong(),UUID.randomUUID());
   check(d2.prepareSpendDurably(held)==HiveSpendJournal.Result.APPLIED,"held claim");
   l2.testUnloaded.add(unloaded);l2.testSetBlockSucceeds=false;
   HeartBirthInfection.apply(l2,h2);
   check(l2.getBlockState(blocked).is(Blocks.DIRT) && l2.getBlockState(unloaded).is(Blocks.DIRT),"held and unloaded protected");
   check(d2.claimsSeedPosition(failed.asLong()) && d2.hasPendingSpend(h2hive,HiveSpendJournal.Action.HEART_SEED_FLESH),"uncertain mutation remains fenced");
   var d2disk=HiveEconomyData.openExisting(root.resolve("safety/data/carnis_hive_economy_v6.dat"));
   check(d2disk.claimsSeedPosition(failed.asLong()),"uncertain hold survives reload");
   var manual=new ServerLevel(new MinecraftServer(root),"manual"); var mp=new BlockPos(8,65,8);var mh=new PulsingHeartBlockEntity(mp);
   manual.testBlockEntities.put(mp,mh);manual.testStates.put(mp,ModBlocks.PULSING_HEART.get().defaultBlockState());
   for(int x=-3;x<=3;x++)for(int z=-3;z<=3;z++) {var state=Blocks.DIRT.defaultBlockState();state.solid=true;manual.testStates.put(mp.offset(x,-1,z),state);}
   var manualSource=UUID.randomUUID();check(ManualHiveBootstrap.heart(manual,mh,manualSource),"manual heart registered");
   var md=HiveEconomyStore.attachExisting(manual);var mhive=mh.economicHiveId();
   check(md.available(mhive)==150 && md.reserve(mhive)==100 && ManualHiveBootstrap.claimStar(manual,mh),"manual star durable claim");
   HeartBirthInfection.apply(manual,mh);int manualCount=0;
   for(int r=1;r<=3;r++)for(int x=-1;x<=1;x++)for(int z=-1;z<=1;z++)if(x!=0||z!=0)
    if(mhive.equals(SeedFleshEconomy.owner(manual,mp.offset(x*r,-1,z*r)))) manualCount++;
   check(manualCount==24 && md.available(mhive)==150,"manual star makes 24 owned free flesh blocks");
   check(!ManualHiveBootstrap.claimStar(manual,mh),"manual star never reclaims");
   System.out.println("HeartBirthInfectionTest: PASS (actual star and journal, stub world; not Forge gameplay)");
  } finally {try(var s=Files.walk(root)){s.sorted(Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
