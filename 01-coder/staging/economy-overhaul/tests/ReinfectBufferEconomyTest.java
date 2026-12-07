import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.*;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicInteger;

public final class ReinfectBufferEconomyTest {
 static void check(boolean b,String message){if(!b)throw new AssertionError(message);}
 static BlockState ground(ServerLevel l,BlockPos p){var s=new BlockState();s.type=new Object();s.solid=true;l.testStates.put(p,s);return s;}
 record Fixture(ServerLevel level,HiveEconomyData data,UUID hive,BlockPos source,BlockPos target,BlockState buffer) { }
 static Fixture fixture(Path root,String dimension,ModBlocks.Entry type,Direction dir)throws Exception {
  var l=new ServerLevel(new MinecraftServer(root),dimension);var mob=new Mob();var origin=UUID.randomUUID();
  check(HiveFocusGame.infect(l,origin,mob,new BlockPos(0,64,0)),"focus");
  var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(origin).plan().hive();
  var tissue=new BlockPos(8,64,0);check(SeedFleshEconomy.seed(l,mob,tissue,ground(l,tissue)),"tissue");
  var source=new BlockPos(3,64,0);var target=source.relative(dir);var host=ground(l,target);
  var state=ModBlocks.FLESH_VEINS.get().defaultBlockState();state.testFace=dir;
  check(VeinGrowthEconomy.grow(l,tissue,source,dir,state,()->true),"vein");
  state.testTier=4;((FleshVeinsBlockEntity)l.getBlockEntity(source)).setAbsorptionPending(true);
  var buffer=type.get().defaultBlockState();
  check(AbsorbBufferEconomy.convert(l,source,dir,host,buffer,()->true),"buffer");
  return new Fixture(l,data,hive,source,target,buffer);
 }
 static void removeSource(Fixture f){f.level.testStates.put(f.source,new BlockState());f.level.testBlockEntities.remove(f.source);}
 public static void main(String[] args)throws Exception {
  Path root=Files.createTempDirectory("reinfect-test-");
  try {
   var types=new ModBlocks.Entry[]{ModBlocks.VEINED_SOIL,ModBlocks.CALCIFIED_STONE,ModBlocks.POROUS_BONE_BLOCK};
   var outputs=new ModBlocks.Entry[]{ModBlocks.LIVING_FLESH,ModBlocks.FIREPROOF_FLESH,ModBlocks.OSSIFIED_FLESH};
   var dirs=new Direction[]{Direction.NORTH,Direction.DOWN,Direction.EAST};
   for(int i=0;i<3;i++){
    var f=fixture(root,"success-"+i,types[i],dirs[i]);var l=f.level;var d=f.data;var out=outputs[i].get().defaultBlockState();
    var times=new AtomicInteger();int calls=l.testSetCalls;
    check(!ReinfectBufferEconomy.convert(l,f.source,dirs[i],f.buffer,out,()->times.incrementAndGet()==1)
      && d.available(f.hive)==145 && d.held(f.hive)==0 && calls==l.testSetCalls,"pre-mutation failure refunded");
    l.testSetHook=()->{check(d.claimsSpendPosition(f.source.asLong())&&d.claimsSpendPosition(f.target.asLong()),"both positions held");
      check(!TissueBufferEconomy.legacyMutationAllowed(l,f.target),"legacy fenced");removeSource(f);};
    check(ReinfectBufferEconomy.convert(l,f.source,dirs[i],f.buffer,out,()->true),"conversion succeeds");l.testSetHook=null;
    check(d.available(f.hive)==140 && d.held(f.hive)==0 && f.hive.equals(SeedFleshEconomy.owner(l,f.target)),"flesh receipt");
    var be=(FleshTransitionBlockEntity)l.getBlockEntity(f.target);UUID tx=be.economicInstanceId();var nbt=be.saveForTest();
    var cloned=new FleshTransitionBlockEntity();cloned.loadForTest(nbt);l.testBlockEntities.put(f.target,cloned);
    check(f.hive.equals(SeedFleshEconomy.owner(l,f.target)),"flesh NBT round trip");
    var copy=f.target.offset(8,0,0);l.testStates.put(copy,out);var copyBe=new FleshTransitionBlockEntity();copyBe.loadForTest(nbt);l.testBlockEntities.put(copy,copyBe);
    check(SeedFleshEconomy.owner(l,copy)==null,"copied identity rejected");
    l.testStates.put(f.target,outputs[(i+1)%3].get().defaultBlockState());
    check(SeedFleshEconomy.owner(l,f.target)==null,"different output family rejected");l.testStates.put(f.target,out);
    var disk=HiveEconomyData.openExisting(root.resolve("success-"+i+"/data/carnis_hive_economy_v6.dat"));
    check(disk.spend(tx).state()==HiveSpendJournal.State.COMMITTED && !disk.hasPendingReinfection(f.hive),"commit durable");
   }
   var mismatch=fixture(root,"mismatch",ModBlocks.POROUS_BONE_BLOCK,Direction.NORTH);
   check(!ReinfectBufferEconomy.convert(mismatch.level,mismatch.source,Direction.NORTH,mismatch.buffer,ModBlocks.LIVING_FLESH.get().defaultBlockState(),()->true)
     && mismatch.data.available(mismatch.hive)==145,"bone mapping refused");
   var be=(HiveStructureBlockEntity)mismatch.level.getBlockEntity(mismatch.target);
   var unbound=new HiveStructureBlockEntity();mismatch.level.testBlockEntities.put(mismatch.target,unbound);
   check(!ReinfectBufferEconomy.convert(mismatch.level,mismatch.source,Direction.NORTH,mismatch.buffer,ModBlocks.OSSIFIED_FLESH.get().defaultBlockState(),()->true)
     && mismatch.data.held(mismatch.hive)==0,"unproved buffer refused");
   mismatch.level.testBlockEntities.put(mismatch.target,be);
   UUID all=UUID.randomUUID();check(mismatch.data.tryReserve(mismatch.hive,all,145,TreasuryLedger.Priority.GROWTH),"reserve all");
   check(!ReinfectBufferEconomy.convert(mismatch.level,mismatch.source,Direction.NORTH,mismatch.buffer,ModBlocks.OSSIFIED_FLESH.get().defaultBlockState(),()->true)
      && !mismatch.data.hasPendingReinfection(mismatch.hive),"no money no operation");
   var foreign=fixture(root,"foreign",ModBlocks.VEINED_SOIL,Direction.NORTH);
   var visitor=new Mob();var visitorSeed=UUID.randomUUID();
   check(HiveFocusGame.infect(foreign.level,visitorSeed,visitor,new BlockPos(80,64,0)),"second hive");
   var visitorTissue=new BlockPos(21,64,0);check(SeedFleshEconomy.seed(foreign.level,visitor,visitorTissue,ground(foreign.level,visitorTissue)),"foreign tissue");
   removeSource(foreign);var foreignVein=ModBlocks.FLESH_VEINS.get().defaultBlockState();foreignVein.testFace=Direction.NORTH;
   check(!VeinGrowthEconomy.grow(foreign.level,visitorTissue,foreign.source,Direction.NORTH,foreignVein,()->true),"foreign vein cannot grow on another hive's buffer");
   check(!ReinfectBufferEconomy.convert(foreign.level,foreign.source,Direction.NORTH,foreign.buffer,ModBlocks.LIVING_FLESH.get().defaultBlockState(),()->true)
       && foreign.data.held(foreign.hive)==0,"different hives cannot convert");
   var fault=fixture(root,"fault",ModBlocks.VEINED_SOIL,Direction.SOUTH);
   fault.level.testSetHook=()->removeSource(fault);fault.level.testSetThrowsAfter=true;
   check(!ReinfectBufferEconomy.convert(fault.level,fault.source,Direction.SOUTH,fault.buffer,ModBlocks.LIVING_FLESH.get().defaultBlockState(),()->true),"post mutation fault");
   check(fault.data.held(fault.hive)==5 && fault.data.hasPendingReinfection(fault.hive)
      && fault.data.claimsSpendPosition(fault.source.asLong()) && fault.data.claimsSpendPosition(fault.target.asLong())
      && SeedFleshEconomy.owner(fault.level,fault.target)==null,"fault keeps both positions held and result untrusted");
   var loaded=HiveEconomyData.openExisting(root.resolve("fault/data/carnis_hive_economy_v6.dat"));
   check(loaded.hasPendingReinfection(fault.hive)&&loaded.claimsSpendPosition(fault.source.asLong())&&loaded.claimsSpendPosition(fault.target.asLong()),"pending and indexes survive reload");
   var refused=fixture(root,"set-refused",ModBlocks.VEINED_SOIL,Direction.UP);refused.level.testSetBlockSucceeds=false;
   check(!ReinfectBufferEconomy.convert(refused.level,refused.source,Direction.UP,refused.buffer,ModBlocks.LIVING_FLESH.get().defaultBlockState(),()->true)
      && refused.data.held(refused.hive)==5 && refused.data.hasPendingReinfection(refused.hive),"setBlock false is uncertain");
   var unloaded=fixture(root,"unloaded",ModBlocks.VEINED_SOIL,Direction.UP);unloaded.level.testUnloaded.add(unloaded.target);
   check(!ReinfectBufferEconomy.convert(unloaded.level,unloaded.source,Direction.UP,unloaded.buffer,ModBlocks.LIVING_FLESH.get().defaultBlockState(),()->true)
      && unloaded.data.held(unloaded.hive)==0,"unloaded refused without hold");
   var changed=fixture(root,"source-changed",ModBlocks.CALCIFIED_STONE,Direction.WEST);
   changed.level.testSetHook=()->{var s=ModBlocks.FLESH_VEINS.get().defaultBlockState();s.testFace=Direction.WEST;changed.level.testStates.put(changed.source,s);changed.level.testBlockEntities.put(changed.source,new FleshVeinsBlockEntity());};
   check(!ReinfectBufferEconomy.convert(changed.level,changed.source,Direction.WEST,changed.buffer,ModBlocks.OSSIFIED_FLESH.get().defaultBlockState(),()->true)
       && changed.data.held(changed.hive)==5,"surviving or substituted source remains uncertain");
   System.out.println("ReinfectBufferEconomyTest: PASS (stubbed callbacks, fake NBT and disk)");
  } finally {try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
