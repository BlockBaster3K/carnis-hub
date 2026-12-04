import com.carnis.mod.block.SynapticPylonBlock;
import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;

public final class PylonWorldFenceTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static void part(ServerLevel l,BlockPos root,int i){SynapticPylonEconomyTest.part(l,root,i);}
 static void clear(ServerLevel l,BlockPos p){l.testStates.put(p,new BlockState());l.testBlockEntities.remove(p);}
 static HiveSpendJournal.Plan claim(HiveEconomyData d,UUID h,BlockPos pos){
  var p=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),h,HiveSpendJournal.Action.INFECT_BLOCK,pos.asLong(),UUID.randomUUID());
  check(d.beginSpend(p)==HiveSpendJournal.Result.APPLIED,"claim");return p;
 }
 static void release(HiveEconomyData d,HiveSpendJournal.Plan p){check(d.settleSpend(p.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release");}
 public static void main(String[] args)throws Exception{
  var root=Files.createTempDirectory("pylon-world-");
  try{
   var l=new ServerLevel(new MinecraftServer(root),"overworld"); var mob=new Mob(); var seed=UUID.randomUUID();
   check(HiveFocusGame.infect(l,seed,mob,new BlockPos(0,64,0)),"hive");var data=HiveEconomyStore.attachExisting(l);UUID hive=data.starter(seed).plan().hive();check(data.credit(hive,500),"fund");
   var p=new BlockPos(10,64,10);part(l,p,0);
   check(!PylonWorldFence.auraAllowed(l,p),"partial base cannot project");
   check(PylonWorldFence.assembleLegacy(l,p) && PylonWorldFence.auraAllowed(l,p),"legacy item builds complete unbound shape");
   var claim=claim(data,hive,p.above(3));check(!PylonWorldFence.auraAllowed(l,p),"pending claim pauses aura");release(data,claim);
   var originalUpper=l.getBlockEntity(p.above(2)); var corrupt=new HiveStructureBlockEntity();
   var partial=new net.minecraft.nbt.CompoundTag();partial.putUUID("carnis:economy_hive",hive);corrupt.loadForTest(partial);
   l.testBlockEntities.put(p.above(2),corrupt);check(!PylonWorldFence.auraAllowed(l,p),"corrupt part never falls back to legacy");l.testBlockEntities.put(p.above(2),originalUpper);
   var conflict=UUID.randomUUID();check(data.bindBlock(p.above(2).asLong(),conflict,hive,HiveOwnership.BlockKind.ORGAN),"foreign index");
   check(!PylonWorldFence.auraAllowed(l,p),"index under legacy segment prevents fallback");check(data.removeBlock(p.above(2).asLong(),conflict),"index released");
   l.testUnloaded.add(p.above(2));check(!PylonWorldFence.auraAllowed(l,p),"unloaded segment pauses aura");l.testUnloaded.clear();
   var boundId=UUID.randomUUID();for(int i=0;i<4;i++)check(((HiveStructureBlockEntity)l.getBlockEntity(p.above(i))).bindEconomicPylon(hive,boundId),"bind segment");
   check(!PylonWorldFence.auraAllowed(l,p),"bound pylon without index cannot use legacy aura");
   check(data.bindBlock(p.asLong(),boundId,hive,HiveOwnership.BlockKind.SYNAPTIC_PYLON) && PylonWorldFence.auraAllowed(l,p),"matching complete paid pylon active");
   var saved=l.getBlockEntity(p.above(2));l.testBlockEntities.put(p.above(2),new HiveStructureBlockEntity());
   check(!PylonWorldFence.auraAllowed(l,p),"mixed identity pauses aura");l.testBlockEntities.put(p.above(2),saved);
   var broken=p.above(3);var old=l.getBlockState(broken);clear(l,broken);PylonWorldFence.cascade(l,broken,old);
   check(l.getBlockState(p).is(ModBlocks.SYNAPTIC_PYLON.get()) && data.block(p.asLong())!=null,"bound base not cascade-deleted");
   check(data.removeBlock(p.asLong(),boundId),"clear indexed fixture");
   var item=new BlockPos(30,64,30);part(l,item,0);var future=item.above(3);
   l.testSetHook=()->l.testStates.put(future,ModBlocks.NERVE_PILLAR.get().defaultBlockState());
   check(!PylonWorldFence.assembleLegacy(l,item),"callback obstructed later item part");l.testSetHook=null;
   check(l.getBlockState(item.above()).is(ModBlocks.SYNAPTIC_PYLON.get()) && l.getBlockState(future).is(ModBlocks.NERVE_PILLAR.get()),"no rollback overwrites callback");
   var swapped=new BlockPos(40,64,40);part(l,swapped,0);
   l.testSetHook=()->l.testBlockEntities.put(swapped,new HiveStructureBlockEntity());
   check(!PylonWorldFence.assembleLegacy(l,swapped),"callback replaced physical base");l.testSetHook=null;
   check(l.getBlockState(swapped.above(2)).isAir(),"no later cell changed after base swap");
   var claimed=new BlockPos(50,64,50);part(l,claimed,0);claim=claim(data,hive,claimed.above(2).offset(1,0,0));
   check(!PylonWorldFence.assembleLegacy(l,claimed) && l.getBlockState(claimed.above()).isAir(),"adjacent hold blocks item construction");release(data,claim);
   l.testBorder.allowed=false;check(!PylonWorldFence.assembleLegacy(l,claimed),"border checked");l.testBorder.allowed=true;
   var legacy=new BlockPos(70,64,70);for(int i=0;i<4;i++)part(l,legacy,i);
   var tr=legacy.above(3);old=l.getBlockState(tr);clear(l,tr);var far=legacy.above(2);
   final HiveSpendJournal.Plan[] during={null};final BlockState triggerOld=old;
   l.testRemoveHook=()->{if(during[0]==null){during[0]=claim(data,hive,far);PylonWorldFence.cascade(l,tr,triggerOld);}};
   PylonWorldFence.cascade(l,tr,old);l.testRemoveHook=null;
   check(l.getBlockState(legacy).isAir() && l.getBlockState(far).is(ModBlocks.SYNAPTIC_PYLON.get()),"callback hold stops and reentrant cascade does not bypass fence");release(data,during[0]);
   var clean=new BlockPos(90,64,90);for(int i=0;i<4;i++)part(l,clean,i);var ct=clean.above(3);old=l.getBlockState(ct);clear(l,ct);
   PylonWorldFence.cascade(l,ct,old);check(l.getBlockState(clean).isAir() && l.getBlockState(clean.above()).isAir(),"unambiguous legacy cascade");
   var legacyRoot=root.resolve("uninitialized");var uninitialized=new ServerLevel(new MinecraftServer(legacyRoot),"overworld");
   var lp=new BlockPos(5,64,5);part(uninitialized,lp,0);
   check(PylonWorldFence.assembleLegacy(uninitialized,lp) && PylonWorldFence.auraAllowed(uninitialized,lp),"uninitialized legacy world still builds and projects");
   var missingRoot=root.resolve("missing");Files.createDirectories(missingRoot.resolve("data"));Files.createFile(missingRoot.resolve("data/carnis_hive_economy_v6.initialized"));
   var missing=new ServerLevel(new MinecraftServer(missingRoot),"overworld");for(int i=0;i<4;i++)part(missing,clean,i);
   check(!PylonWorldFence.auraAllowed(missing,clean),"missing initialized economy fails closed");
   var itemMissing=new BlockPos(120,64,120);part(missing,itemMissing,0);
   check(!PylonWorldFence.assembleLegacy(missing,itemMissing) && missing.getBlockState(itemMissing.above()).isAir(),"item assembly fails closed with missing treasury");
   System.out.println("PylonWorldFenceTest: PASS (actual helper; stubbed world, fake NBT and simulated callbacks)");
  }finally{try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
