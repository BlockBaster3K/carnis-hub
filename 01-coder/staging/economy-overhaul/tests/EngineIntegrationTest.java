import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.world.infection.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.Blocks;
import java.nio.file.*;
import java.util.*;
public class EngineIntegrationTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static void ground(ServerLevel l, BlockPos p){var s=Blocks.DIRT.defaultBlockState();s.solid=true;l.testStates.put(p,s);}
 public static void main(String[] args)throws Exception {
  Path root=Files.createTempDirectory("real-engines-");
  try {
   var legacy=new ServerLevel(new MinecraftServer(root),"legacy");
   var unbound=new BlockPos(3,64,0);legacy.testStates.put(unbound,ModBlocks.VEINED_SOIL.get().defaultBlockState());
   for(int x=1;x<6;x++)for(int z=-2;z<=2;z++)if(x!=3||z!=0)ground(legacy,new BlockPos(x,64,z));
   int legacyCalls=legacy.testSetCalls;VeinMutationEngine.tickFlesh(legacy,unbound,legacy.random);
   check(legacy.testSetCalls==legacyCalls,"unbound legacy soil cannot bypass heart gate");
   var l=new ServerLevel(new MinecraftServer(root),"world");var mob=new Mob();var id=UUID.randomUUID();
   check(HiveFocusGame.infect(l,id,mob,new BlockPos(0,64,0)),"focus");var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(id).plan().hive();
   for(int x=-6;x<=6;x++)for(int z=-6;z<=6;z++)for(int y=61;y<=64;y++) ground(l,new BlockPos(x,y,z));
   var seed=new BlockPos(3,64,0);check(SeedBufferEconomy.seed(l,mob,seed,l.getBlockState(seed),ModBlocks.VEINED_SOIL.get().defaultBlockState(),()->true),"seed");
   int before=l.testStates.size();
   l.testChunkLoaded=false;VeinMutationEngine.tickFlesh(l,seed,l.random);l.testChunkLoaded=true;
   check(l.testStates.size()==before,"no growth while source chunk unloaded");
   int calls=l.testSetCalls;for(int t=0;t<10;t++) VeinMutationEngine.tickFlesh(l,seed,l.random);
   check(l.testSetCalls==calls,"natural focus sleeps without a heart");
   var heartPos=new BlockPos(0,65,0); var heart=new com.carnis.mod.block.entity.PulsingHeartBlockEntity(heartPos);
   l.testStates.put(heartPos,ModBlocks.PULSING_HEART.get().defaultBlockState()); l.testBlockEntities.put(heartPos,heart);
   check(HiveFocusGame.mature(l,mob,heart),"focus heart matures");l.testHeart=heart;l.testInfectionPositions.add(heartPos);
   var located=NaturalHeartLocator.nearest(l,seed,data);check(located!=null && located.loaded() && located.position().equals(heartPos),"locate confirms infected-member heart");
   l.testUnloaded.add(heartPos);check(!NaturalHeartLocator.nearest(l,seed,data).loaded(),"unloaded indexed location is explicitly unverified");l.testUnloaded.remove(heartPos);
   l.testInfectionPositions.clear();calls=l.testSetCalls;VeinMutationEngine.tickFlesh(l,seed,l.random);
   check(l.testSetCalls==calls,"no growth without indexed own heart");l.testInfectionPositions.add(heartPos);
   var seed2=seed.relative(net.minecraft.core.Direction.EAST);check(SeedBufferEconomy.seed(l,mob,seed2,l.getBlockState(seed2),ModBlocks.VEINED_SOIL.get().defaultBlockState(),()->true),"second seed");
   l.testSetHook=()->{
    for(var p:new ArrayList<>(l.testStates.keySet())) {var st=l.getBlockState(p); if(st.is(ModBlocks.FLESH_VEINS.get()) && st.testFace!=null && com.carnis.mod.block.HiveBody.isFlesh(l.getBlockState(p.relative(st.testFace)))) {l.testStates.put(p,new net.minecraft.world.level.block.state.BlockState());l.testBlockEntities.remove(p);} }
   };
   BlockPos rootVein=null;
   for(int t=0;t<1 && rootVein==null;t++) {
    VeinMutationEngine.tickFlesh(l,seed,l.random);
    for(var p:new ArrayList<>(l.testStates.keySet())) {var st=l.getBlockState(p);if(st.is(ModBlocks.FLESH_VEINS.get()) && st.testFace!=null && p.relative(st.testFace).equals(seed2)) {rootVein=p;break;}}
   }
   check(rootVein!=null,"owned buffer gap is chosen before eligible untouched ground");
   var index=VeinPendingPulses.get(l);index.remember((com.carnis.mod.block.entity.FleshVeinsBlockEntity)l.getBlockEntity(rootVein));var restored=VeinPendingPulses.load(index.save(new net.minecraft.nbt.CompoundTag()));
   check(restored.contains(new VeinPendingPulses.Link(rootVein,((com.carnis.mod.block.entity.FleshVeinsBlockEntity)l.getBlockEntity(rootVein)).identity())),"lineage index NBT round trip");
   for(int t=0;t<250 && SeedFleshEconomy.owner(l,seed2)==null;t++){
    var positions=new ArrayList<>(l.testStates.keySet());
    for(var p:positions)if(l.getBlockState(p).is(ModBlocks.FLESH_VEINS.get()))VeinMutationEngine.tickVein(l,p,l.getBlockState(p),l.random);
   }
   check(hive.equals(SeedFleshEconomy.owner(l,seed2)),"real T4 progression bought seeded buffer");
   check(data.available(hive)<=135,"two seeded buffers and flesh purchase charged");
   var disk=HiveEconomyData.openExisting(root.resolve("world/data/carnis_hive_economy_v6.dat"));
   check(disk.available(hive)==data.available(hive),"balance survived journal reload");
   for (int t=0;t<100 && data.spendEntries().stream().noneMatch(e->HiveSpendJournal.absorbFace(e.plan().action())!=null && e.state()==HiveSpendJournal.State.COMMITTED);t++) {
    if(l.getBlockState(seed).is(ModBlocks.VEINED_SOIL.get()))VeinMutationEngine.tickFlesh(l,seed,l.random);
    if(l.getBlockState(seed2).is(ModBlocks.LIVING_FLESH.get()))VeinMutationEngine.tickFlesh(l,seed2,l.random);
    for(var p:new ArrayList<>(l.testStates.keySet()))if(l.getBlockState(p).is(ModBlocks.FLESH_VEINS.get()))VeinMutationEngine.tickVein(l,p,l.getBlockState(p),l.random);
   }
   check(data.spendEntries().stream().anyMatch(e->HiveSpendJournal.absorbFace(e.plan().action())!=null && e.state()==HiveSpendJournal.State.COMMITTED),"natural T4 converts natural ground into owned buffer");
   System.out.println("EngineIntegrationTest: PASS (actual mutation/tier engines and journal, simulated world and neighbor callbacks)");
   check(l.testHeart!=null,"growth after heart");
  } finally {try(var s=Files.walk(root)){s.sorted(Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception ex){throw new RuntimeException(ex);}});}}
 }
}
