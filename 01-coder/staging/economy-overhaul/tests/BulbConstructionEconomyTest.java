import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.FleshBulbBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.nbt.NbtIo;
import java.nio.file.Files;
import java.util.List;
import java.util.UUID;

public final class BulbConstructionEconomyTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static class F {
  final ServerLevel l; final Mob m=new Mob(); final HiveEconomyData data; final UUID hive;
  final BlockPos pos=new BlockPos(5,64,0); final BlockState bulb=ModBlocks.FLESH_BULB.get().defaultBlockState();
  F(MinecraftServer s,String dimension)throws Exception {
   l=new ServerLevel(s,dimension);m.testLevel=l;m.testPos=pos;l.testEntities.put(m.getUUID(),m);
   var seed=UUID.randomUUID();check(HiveFocusGame.infect(l,seed,m,new BlockPos(0,64,0)),"focus");
   data=HiveEconomyStore.attachExisting(l);hive=data.starter(seed).plan().hive();
   l.testStates.put(pos.below(),new BlockState());l.testStates.get(pos.below()).type=new Object();
  }
  boolean build(){return BulbConstructionEconomy.build(l,pos,m,bulb,()->true);}
 }
 public static void main(String[]args)throws Exception{
  var root=Files.createTempDirectory("bulb-build-");
  try{
   var server=new MinecraftServer(root);
   var f=new F(server,"success");
   f.l.testSetHook=()->{
    var node=(FleshBulbBlockEntity)f.l.getBlockEntity(f.pos);
    check(!BulbConstructionEconomy.legacyHatchAllowed(f.l,f.pos,node),"unbound output fenced inside callback");
    try {
     var during=HiveEconomyData.openExisting(root.resolve("success/data/carnis_hive_economy_v6.dat"));
     check(during.held(f.hive)==5 && during.claimsSpendPosition(f.pos.asLong()) && during.claimsSpendPosition(f.pos.below().asLong()),"hold persisted before placement");
    } catch (Exception ex) { throw new RuntimeException(ex); }
   };
   check(f.build(),"paid construction");f.l.testSetHook=null;
   var node=(FleshBulbBlockEntity)f.l.getBlockEntity(f.pos);var id=node.economicInstanceId();
   check(f.hive.equals(node.economicHiveId()) && f.data.block(f.pos.asLong()).instance().equals(id),"bound bulb identity and index");
   var disk=HiveEconomyData.openExisting(root.resolve("success/data/carnis_hive_economy_v6.dat"));
   check(disk.available(f.hive)==145 && disk.held(f.hive)==0 && disk.spend(id).state()==HiveSpendJournal.State.COMMITTED
       && disk.spend(id).plan().sourceInstance().equals(f.m.getUUID())
       && disk.hasConsumedBulbBuilder(f.m.getUUID()),"build receipt and builder index persisted");
   var second=f.pos.offset(3,0,0);f.l.testStates.put(second.below(),f.l.testStates.get(f.pos.below()));
   check(!BulbConstructionEconomy.build(f.l,second,f.m,f.bulb,()->true),"old maggot cannot build twice");
   var replayId=UUID.randomUUID();var replay=new HiveSpendJournal.Plan(replayId,f.hive,HiveSpendJournal.Action.BUILD_BULB,5,
       second.asLong(),replayId,f.m.blockPosition().asLong(),f.m.getUUID());
   check(f.data.beginSpend(replay)==HiveSpendJournal.Result.CONFLICT && disk.beginSpend(replay)==HiveSpendJournal.Result.CONFLICT,
       "duplicate builder blocked by journal before and after reload");
   f.m.getPersistentData().remove("carnis:economy_hive");
   check(!LegacyMemberFence.allowed(f.l,f.m),"restored unbound NBT cannot switch builder to free legacy path");
   check(BulbBirthEconomy.hatch(f.l,f.pos,node,List.of(new Mob()))==BulbBirthEconomy.Outcome.HATCHED
       && f.data.available(f.hive)==120,"subsequent birth has separate 25 cost");

   var poor=new F(server,"poor");
   check(poor.data.tryReserve(poor.hive,UUID.randomUUID(),148,TreasuryLedger.Priority.GROWTH),"spendable reduced");
   check(!poor.build() && poor.l.testSetCalls==0,"insufficient funds blocks mutation");
   var bad=new F(server,"replaced");bad.l.testSetHook=()->{var imp=new Mob();imp.uuid=bad.m.uuid;imp.testLevel=bad.l;bad.l.testEntities.put(imp.uuid,imp);};
   check(!bad.build() && bad.data.held(bad.hive)==5,"member replacement leaves hold");
   var unbound=(FleshBulbBlockEntity)bad.l.getBlockEntity(bad.pos);
   check(unbound.economicHiveId()==null && !BulbConstructionEconomy.legacyHatchAllowed(bad.l,bad.pos,unbound),"uncertain unbound bulb cannot hatch free");
   disk=HiveEconomyData.openExisting(root.resolve("replaced/data/carnis_hive_economy_v6.dat"));
   check(disk.held(bad.hive)==5 && disk.hasConsumedBulbBuilder(bad.m.uuid),"uncertain hold survives restart");
   var fail=new F(server,"failure");fail.l.testSetBlockSucceeds=false;
   check(!fail.build() && fail.data.held(fail.hive)==5 && fail.data.claimsSpendPosition(fail.pos.asLong()),"setter rejection retains hold");
   var thrown=new F(server,"thrown");thrown.l.testSetThrowsAfter=true;
   check(!thrown.build() && thrown.data.held(thrown.hive)==5,"throw after mutation retains hold");
   unbound=(FleshBulbBlockEntity)thrown.l.getBlockEntity(thrown.pos);
   check(!BulbConstructionEconomy.legacyHatchAllowed(thrown.l,thrown.pos,unbound),"exception output fenced");
   var io=new F(server,"io");NbtIo.failWrites=true;try{check(!io.build() && io.l.testSetCalls==0 && io.data.isWriteFailed(),"failed hold never mutates world");}finally{NbtIo.failWrites=false;}
   var cancel=new F(server,"cancel");var siteChecks=new int[1];
   check(!BulbConstructionEconomy.build(cancel.l,cancel.pos,cancel.m,cancel.bulb,()->++siteChecks[0]==1),"changed site before action refused");
   check(cancel.l.testSetCalls==0 && cancel.data.held(cancel.hive)==0 && cancel.data.available(cancel.hive)==150
       && !cancel.data.hasConsumedBulbBuilder(cancel.m.uuid),"pre-action cancellation refunded");
   check(cancel.build(),"refunded builder can retry");
   var support=new F(server,"support");support.l.testSetHook=()->support.l.testBlockEntities.put(support.pos.below(),new Object());
   check(!support.build() && support.data.held(support.hive)==5,"support changed during callback retains hold");
   unbound=(FleshBulbBlockEntity)support.l.getBlockEntity(support.pos);
   check(!BulbConstructionEconomy.legacyHatchAllowed(support.l,support.pos,unbound),"changed support output cannot hatch free");
   var fleshSite=new F(server,"flesh-site");var floor=fleshSite.pos.below();
   var oldFloor=fleshSite.l.getBlockState(floor);
   check(SeedFleshEconomy.seed(fleshSite.l,fleshSite.m,floor,oldFloor),"seed own flesh support");
   check(BulbConstructionEconomy.mayBuild(fleshSite.l,fleshSite.pos,fleshSite.m,fleshSite.bulb),"own flesh selectable");
   check(fleshSite.build() && fleshSite.data.available(fleshSite.hive)==140,"bulb built on own confirmed flesh for 5");
   var fleshChanged=new F(server,"flesh-changed");floor=fleshChanged.pos.below();oldFloor=fleshChanged.l.getBlockState(floor);
   check(SeedFleshEconomy.seed(fleshChanged.l,fleshChanged.m,floor,oldFloor),"seed for callback");
   fleshChanged.l.testSetHook=()->fleshChanged.l.testBlockEntities.put(fleshChanged.pos.below(),new com.carnis.mod.block.entity.FleshTransitionBlockEntity());
   check(!fleshChanged.build() && fleshChanged.data.held(fleshChanged.hive)==5,"changed flesh support retains hold");
   var stranger=new F(server,"foreign-flesh");var outsider=new Mob();var outsideSeed=UUID.randomUUID();
   check(HiveFocusGame.infect(stranger.l,outsideSeed,outsider,new BlockPos(100,64,0)),"foreign hive");
   floor=stranger.pos.below();oldFloor=stranger.l.getBlockState(floor);
   check(SeedFleshEconomy.seed(stranger.l,outsider,floor,oldFloor),"foreign flesh seed");
   check(!BulbConstructionEconomy.mayBuild(stranger.l,stranger.pos,stranger.m,stranger.bulb) && !stranger.build(),"foreign flesh blocked before animation and placement");
   check(!BulbConstructionEconomy.mayBuild(poor.l,poor.pos,poor.m,poor.bulb),"poor hive does not select site");
   var legacy=new F(server,"legacy");var legacyNode=new FleshBulbBlockEntity();legacy.l.testStates.put(legacy.pos,legacy.bulb);legacy.l.testBlockEntities.put(legacy.pos,legacyNode);
   check(BulbConstructionEconomy.legacyHatchAllowed(legacy.l,legacy.pos,legacyNode),"genuine unbound bulb remains legacy");
   check(legacy.data.bindBlock(legacy.pos.asLong(),UUID.randomUUID(),legacy.hive,HiveOwnership.BlockKind.ORGAN)
       && !BulbConstructionEconomy.legacyHatchAllowed(legacy.l,legacy.pos,legacyNode),"conflicting index blocks unbound hatch");
   var claim=new F(server,"claim");var p=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),claim.hive,HiveSpendJournal.Action.INFECT_BLOCK,claim.pos.below().asLong(),UUID.randomUUID());
   check(claim.data.beginSpend(p)==HiveSpendJournal.Result.APPLIED && !claim.build() && claim.l.testSetCalls==0,"support claim blocks construction");
   var ghost=new F(server,"ghost");ghost.l.testEntities.remove(ghost.m.uuid);check(!ghost.build() && ghost.l.testSetCalls==0,"unloaded member denied");
   System.out.println("BulbConstructionEconomyTest: PASS (real accounting; stubbed world and fake NBT)");
  }finally{NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
