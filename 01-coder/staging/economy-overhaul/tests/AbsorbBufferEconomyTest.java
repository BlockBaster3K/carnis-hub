import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicInteger;
public final class AbsorbBufferEconomyTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static BlockState ground(ServerLevel l,BlockPos p){var b=new BlockState();b.type=new Object();b.solid=true;l.testStates.put(p,b);return b;}
 static BlockState vein(){var b=ModBlocks.FLESH_VEINS.get().defaultBlockState();b.testFace=Direction.NORTH;return b;}
 public static void main(String[] args)throws Exception {
  var root=Files.createTempDirectory("absorb-buffer-");
  try {
   var l=new ServerLevel(new MinecraftServer(root),"overworld");var mob=new Mob();var origin=UUID.randomUUID();
   check(HiveFocusGame.infect(l,origin,mob,new BlockPos(0,64,0)),"focus");var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(origin).plan().hive();
   var tissue=new BlockPos(2,64,0);check(SeedFleshEconomy.seed(l,mob,tissue,ground(l,tissue)),"source tissue");
   var v=new BlockPos(3,64,0);var host=v.relative(Direction.NORTH);var hostBefore=ground(l,host);var state=vein();
   check(VeinGrowthEconomy.grow(l,tissue,v,Direction.NORTH,state,()->true),"source vein");
   var entity=(FleshVeinsBlockEntity)l.getBlockEntity(v); state.testTier=4; entity.setAbsorptionPending(true);
   var soil=ModBlocks.VEINED_SOIL.get().defaultBlockState(); var attempts=new AtomicInteger();
   state.testTier=3;
   check(!AbsorbBufferEconomy.convert(l,v,Direction.NORTH,hostBefore,soil,()->true) && data.available(hive)==145,"non-t4 refused");
   state.testTier=4; entity.setAbsorptionPending(false);
   check(!AbsorbBufferEconomy.convert(l,v,Direction.NORTH,hostBefore,soil,()->true) && data.available(hive)==145,"no pending trigger refused");
   entity.setAbsorptionPending(true);
   UUID budgetHold=UUID.randomUUID();check(data.tryReserve(hive,budgetHold,145,TreasuryLedger.Priority.GROWTH),"reserve all remaining funds");
   check(!AbsorbBufferEconomy.convert(l,v,Direction.NORTH,hostBefore,soil,()->attempts.incrementAndGet()==1)
           && data.available(hive)==0 && data.held(hive)==145 && l.testSetCalls==2 && !data.hasPendingAbsorption(hive),"free operation reaches revalidation even without funds");
   l.testSetHook=()->{
    check(data.claimsSpendPosition(v.asLong())&&data.claimsSpendPosition(host.asLong()),"source and host held during callback");
    check(!TissueBufferEconomy.legacyMutationAllowed(l,v) && !TissueBufferEconomy.legacyMutationAllowed(l,host),"legacy paths fenced by claims");
    check(VeinGrowthEconomy.owner(l,v)==null && !TissueBufferEconomy.legacySoilAllowed(l,host),"hold fences source and unbound output");
    var rival=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,v.asLong(),UUID.randomUUID());
    check(data.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT,"source claim excludes rival");
   };
   check(AbsorbBufferEconomy.convert(l,v,Direction.NORTH,hostBefore,soil,()->true) && data.available(hive)==0,"soil absorbed at zero funds"); l.testSetHook=null;
   check(data.refund(budgetHold),"restore funds"); data.flushDurably();
   check(data.available(hive)==145 && data.held(hive)==0 && hive.equals(TissueBufferEconomy.owner(l,host)),"free buffer identity");
   check(TissueBufferEconomy.legacyMutationAllowed(l,host),"released claim no longer blocks unrelated legacy checks");
   check(!TissueBufferEconomy.legacySoilAllowed(l,host) && !TissueBufferEconomy.legacyBufferAllowed(l,host),"owned soil cannot use global fund");
   var plainPos=host.offset(0,0,8); l.testStates.put(plainPos,soil); l.testBlockEntities.put(plainPos,new HiveStructureBlockEntity());
   check(TissueBufferEconomy.legacyBufferAllowed(l,plainPos),"genuine unbound buffer uses legacy fund");
   check(data.bindBlock(plainPos.asLong(),UUID.randomUUID(),hive,HiveOwnership.BlockKind.ORGAN)
       && !TissueBufferEconomy.legacyBufferAllowed(l,plainPos),"indexed unbound impostor rejected");
   check(!AbsorbBufferEconomy.convert(l,v,Direction.NORTH,soil,soil,()->true) && data.available(hive)==145,"existing buffer not charged or absorbed twice");
   var be=(HiveStructureBlockEntity)l.getBlockEntity(host);var tx=be.economicInstanceId();var saved=be.saveForTest();
   var clone=new HiveStructureBlockEntity();clone.loadForTest(saved);l.testBlockEntities.put(host,clone);
   check(hive.equals(TissueBufferEconomy.owner(l,host)),"buffer NBT roundtrip");
   l.testStates.put(host,ModBlocks.CALCIFIED_STONE.get().defaultBlockState());
   check(TissueBufferEconomy.owner(l,host)==null,"same-coordinate changed family cannot use receipt");
   l.testStates.put(host,soil);
   var copy=host.offset(3,0,0);l.testStates.put(copy,soil);var copied=new HiveStructureBlockEntity();copied.loadForTest(saved);l.testBlockEntities.put(copy,copied);
   check(TissueBufferEconomy.owner(l,copy)==null&&!TissueBufferEconomy.legacySoilAllowed(l,copy),"copied identity fenced");
   var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
   check(disk.spend(tx).state()==HiveSpendJournal.State.COMMITTED && disk.available(hive)==145,"committed receipt durable");
   var child=new BlockPos(4,64,-1);ground(l,child.relative(Direction.NORTH));
   check(VeinGrowthEconomy.grow(l,host,child,Direction.NORTH,vein(),()->true) && hive.equals(VeinGrowthEconomy.owner(l,child)),"owned soil grows owned vein");
   var childState=l.getBlockState(child);childState.testTier=4;var childBe=(FleshVeinsBlockEntity)l.getBlockEntity(child);childBe.setAbsorptionPending(true);
   var childHost=child.relative(Direction.NORTH);var old=l.getBlockState(childHost);l.testSetThrowsAfter=true;
   check(!AbsorbBufferEconomy.convert(l,child,Direction.NORTH,old,ModBlocks.CALCIFIED_STONE.get().defaultBlockState(),()->true),"post-world exception");l.testSetThrowsAfter=false;
   check(data.held(hive)==0 && data.hasPendingAbsorption(hive) && TissueBufferEconomy.owner(l,childHost)==null
           && data.claimsSpendPosition(child.asLong()) && data.claimsSpendPosition(childHost.asLong()),"uncertain held and both cells fenced");
   var reloaded=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
   check(reloaded.hasPendingAbsorption(hive) && reloaded.claimsSpendPosition(child.asLong())&&reloaded.claimsSpendPosition(childHost.asLong()),"pending survives restart");
   var blocks=new ModBlocks.Entry[]{ModBlocks.CALCIFIED_STONE,ModBlocks.VEINED_SOIL,ModBlocks.NECROTIC_LOG,ModBlocks.SPORE_MEMBRANE_LEAVES,ModBlocks.POROUS_BONE_BLOCK};
   var directions=new Direction[]{Direction.DOWN,Direction.UP,Direction.NORTH,Direction.SOUTH,Direction.EAST};
   for(int i=0;i<blocks.length;i++){
    var world=new ServerLevel(new MinecraftServer(root),"family-"+i);var member=new Mob();var seed=UUID.randomUUID();
    check(HiveFocusGame.infect(world,seed,member,new BlockPos(0,64,0)),"family focus");
    var familyData=HiveEconomyStore.attachExisting(world);var familyHive=familyData.starter(seed).plan().hive();
    var first=new BlockPos(2,64,0);check(SeedFleshEconomy.seed(world,member,first,ground(world,first)),"family tissue");
    var node=new BlockPos(3,64,0);var face=directions[i];var hostPos=node.relative(face);var oldHost=ground(world,hostPos);
    var veinState=vein();veinState.testFace=face;
    check(VeinGrowthEconomy.grow(world,first,node,face,veinState,()->true),"family vein");
    veinState.testTier=4;((FleshVeinsBlockEntity)world.getBlockEntity(node)).setAbsorptionPending(true);
    check(AbsorbBufferEconomy.convert(world,node,face,oldHost,blocks[i].get().defaultBlockState(),()->true)
        && familyHive.equals(TissueBufferEconomy.owner(world,hostPos)) && familyData.available(familyHive)==145,"each buffer family");
   }
   var changed=new ServerLevel(new MinecraftServer(root),"changed-source"); var changedMob=new Mob(); var changedSeed=UUID.randomUUID();
   check(HiveFocusGame.infect(changed,changedSeed,changedMob,new BlockPos(0,64,0)),"callback focus");
   var changedData=HiveEconomyStore.attachExisting(changed);var changedHive=changedData.starter(changedSeed).plan().hive();
   var sourceTissue=new BlockPos(2,64,0);check(SeedFleshEconomy.seed(changed,changedMob,sourceTissue,ground(changed,sourceTissue)),"callback tissue");
   var node=new BlockPos(3,64,0); var target=node.relative(Direction.NORTH);var original=ground(changed,target);var nodeState=vein();
   check(VeinGrowthEconomy.grow(changed,sourceTissue,node,Direction.NORTH,nodeState,()->true),"callback vein");
   nodeState.testTier=4;var nodeBe=(FleshVeinsBlockEntity)changed.getBlockEntity(node);nodeBe.setAbsorptionPending(true);
   var impostor=new FleshVeinsBlockEntity();impostor.loadForTest(nodeBe.saveForTest());impostor.setAbsorptionPending(true);
   changed.testSetHook=()->changed.testBlockEntities.put(node,impostor);
   check(!AbsorbBufferEconomy.convert(changed,node,Direction.NORTH,original,ModBlocks.VEINED_SOIL.get().defaultBlockState(),()->true)
       && changedData.held(changedHive)==0 && changedData.hasPendingAbsorption(changedHive),"source BE replacement during callback is uncertain even with copied NBT");
   changed.testSetHook=null;
   System.out.println("AbsorbBufferEconomyTest: PASS (stubbed world, fake NBT and disk)");
  } finally { try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});} }
 }
}
