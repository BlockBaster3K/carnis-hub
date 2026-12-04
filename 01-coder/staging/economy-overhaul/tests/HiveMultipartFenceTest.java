import com.carnis.mod.block.HiveMultipart;
import com.carnis.mod.block.entity.*;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;

/** Actual multipart helper against a fake world; remove hooks model synchronous callbacks. */
public final class HiveMultipartFenceTest {
    static void check(boolean value,String message) { if (!value) throw new AssertionError(message); }
    static BlockState air() { return new BlockState(); }
    static void dome(ServerLevel l,BlockPos c) {
        l.testStates.put(c,ModBlocks.NERVE_DOME_CORE.get().defaultBlockState());
        l.testBlockEntities.put(c,new NerveDomeCoreBlockEntity());
        for (int x:new int[]{-1,1}) for (int z:new int[]{-1,1})
            l.testStates.put(c.offset(x,0,z),ModBlocks.NERVE_DOME_SHELL.get().defaultBlockState());
    }
    static void removeDirect(ServerLevel l,BlockPos pos) { l.testStates.put(pos,air()); l.testBlockEntities.remove(pos); }
    static HiveSpendJournal.Plan claim(HiveEconomyData d,UUID hive,BlockPos p) {
        var plan=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,p.asLong(),UUID.randomUUID());
        check(d.beginSpend(plan)==HiveSpendJournal.Result.APPLIED,"claim"); return plan;
    }
    static void release(HiveEconomyData d,HiveSpendJournal.Plan p) {
        check(d.settleSpend(p.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release");
    }
    public static void main(String[] args) throws Exception {
        var root=Files.createTempDirectory("multipart-fence-");
        try {
            var l=new ServerLevel(new MinecraftServer(root),"overworld"); var builder=new Mob(); UUID starter=UUID.randomUUID();
            check(HiveFocusGame.infect(l,starter,builder,new BlockPos(0,64,0)),"hive");
            var d=HiveEconomyStore.attachExisting(l); UUID hive=d.starter(starter).plan().hive(); check(d.credit(hive,500),"fund");
            var c=new BlockPos(20,64,20); dome(l,c); check(HiveMultipart.domeFunctional(l,c),"complete dome effects allowed");
            l.testUnloaded.add(c.offset(-1,0,-1)); check(!HiveMultipart.domeFunctional(l,c),"unloaded dome cannot act"); l.testUnloaded.clear();
            var a=c.offset(-1,0,-1); var b=c.offset(1,0,1);
            var effectHold=claim(d,hive,b); check(!HiveMultipart.domeFunctional(l,c),"claimed dome part cannot project effects"); release(d,effectHold);
            check(HiveMultipart.domeFunctional(l,c),"released dome can project effects"); removeDirect(l,c);
            var held=claim(d,hive,b); HiveMultipart.domeCoreRemoved(l,c);
            check(l.getBlockState(a).is(ModBlocks.NERVE_DOME_SHELL.get()) && l.getBlockState(b).is(ModBlocks.NERVE_DOME_SHELL.get()),"dome entire footprint checked before cascade"); release(d,held);
            final HiveSpendJournal.Plan[] callbackHold={null};
            l.testRemoveHook=()-> { if (callbackHold[0]==null) { callbackHold[0]=claim(d,hive,b); HiveMultipart.domeCoreRemoved(l,c); } };
            HiveMultipart.domeCoreRemoved(l,c); l.testRemoveHook=null;
            check(l.getBlockState(a).isAir() && l.getBlockState(b).is(ModBlocks.NERVE_DOME_SHELL.get()),"callback hold stops next deletion and recursion"); release(d,callbackHold[0]);
            var c2=new BlockPos(40,64,40); dome(l,c2); var removed=c2.offset(-1,0,-1); removeDirect(l,removed);
            check(!HiveMultipart.domeFunctional(l,c2),"damaged dome cannot act");
            var coreEntity=(NerveDomeCoreBlockEntity)l.getBlockEntity(c2); check(coreEntity.bindEconomicIdentity(hive,UUID.randomUUID()),"bound core");
            HiveMultipart.domeShellRemoved(l,removed,ModBlocks.NERVE_DOME_SHELL.get().defaultBlockState(),air());
            check(l.getBlockState(c2).is(ModBlocks.NERVE_DOME_CORE.get()),"unindexed but bound physical core preserved");
            l.testBlockEntities.put(c2,new NerveDomeCoreBlockEntity());
            var coreId=UUID.randomUUID(); check(d.bindBlock(c2.asLong(),coreId,hive,HiveOwnership.BlockKind.DOME),"index");
            HiveMultipart.domeShellRemoved(l,removed,ModBlocks.NERVE_DOME_SHELL.get().defaultBlockState(),air());
            check(l.getBlockState(c2).is(ModBlocks.NERVE_DOME_CORE.get()),"indexed core protected"); check(d.removeBlock(c2.asLong(),coreId),"clear index");
            HiveMultipart.domeShellRemoved(l,removed,ModBlocks.NERVE_DOME_SHELL.get().defaultBlockState(),air());
            check(l.getBlockState(c2).isAir() && l.getBlockState(c2.offset(1,0,1)).isAir(),"unambiguous unbound dome cleans up");
            var c3=new BlockPos(60,64,60); dome(l,c3); removeDirect(l,c3); var otherCore=c3.offset(2,0,0);
            l.testRemoveHook=()->l.testStates.put(otherCore,ModBlocks.NERVE_DOME_CORE.get().defaultBlockState());
            HiveMultipart.domeCoreRemoved(l,c3); l.testRemoveHook=null;
            check(l.getBlockState(c3.offset(-1,0,-1)).isAir() && l.getBlockState(c3.offset(1,0,-1)).is(ModBlocks.NERVE_DOME_SHELL.get()),"callback new shared core stops further shell deletion");
            var c4=new BlockPos(70,64,70); dome(l,c4); var removed4=c4.offset(-1,0,-1); removeDirect(l,removed4);
            l.testRemoveHook=()->l.testStates.put(removed4,ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            HiveMultipart.domeShellRemoved(l,removed4,ModBlocks.NERVE_DOME_SHELL.get().defaultBlockState(),air()); l.testRemoveHook=null;
            check(l.getBlockState(c4).isAir() && l.getBlockState(c4.offset(1,0,1)).is(ModBlocks.NERVE_DOME_SHELL.get()),
                    "callback changing trigger stops shell cascade");
            var top=new BlockPos(80,67,80); var middle=top.below(); var bottom=top.below(2);
            l.testStates.put(top,ModBlocks.SENTINEL_SPIRE.get().defaultBlockState()); l.testBlockEntities.put(top,new SentinelBeaconBlockEntity());
            l.testStates.put(middle,ModBlocks.SPIRE_FLESH.get().defaultBlockState()); l.testStates.put(bottom,ModBlocks.SPIRE_FLESH.get().defaultBlockState());
            check(HiveMultipart.spireFunctional(l,top),"complete spire effects allowed");
            removeDirect(l,bottom); check(!HiveMultipart.spireFunctional(l,top),"damaged spire cannot act"); var spire=(SentinelBeaconBlockEntity)l.getBlockEntity(top); check(spire.bindEconomicIdentity(hive,UUID.randomUUID()),"physical spire identity");
            HiveMultipart.spireRemoved(l,bottom,ModBlocks.SPIRE_FLESH.get().defaultBlockState(),air());
            check(l.getBlockState(top).is(ModBlocks.SENTINEL_SPIRE.get()) && l.getBlockState(middle).is(ModBlocks.SPIRE_FLESH.get()),"bound spire preserved on trunk break");
            l.testBlockEntities.put(top,new SentinelBeaconBlockEntity());
            held=claim(d,hive,middle.offset(1,0,0)); HiveMultipart.spireRemoved(l,bottom,ModBlocks.SPIRE_FLESH.get().defaultBlockState(),air());
            check(l.getBlockState(top).is(ModBlocks.SENTINEL_SPIRE.get()),"adjacent claim stops spire"); release(d,held);
            HiveMultipart.spireRemoved(l,bottom,ModBlocks.SPIRE_FLESH.get().defaultBlockState(),air());
            check(l.getBlockState(top).isAir() && l.getBlockState(middle).isAir(),"legacy spire cleans up");
            var base=new BlockPos(100,64,100); var tip=base.above(); l.testStates.put(base,ModBlocks.THORN_WHIP.get().defaultBlockState());
            l.testBlockEntities.put(base,new ThornWhipBlockEntity()); l.testStates.put(tip,ModBlocks.THORN_WHIP_TIP.get().defaultBlockState());
            check(HiveMultipart.whipFunctional(l,base),"complete whip effects allowed");
            var whipIndex=UUID.randomUUID(); check(d.bindBlock(base.asLong(),whipIndex,hive,HiveOwnership.BlockKind.WHIP),"registered whip");
            check(HiveMultipart.whipFunctional(l,base),"registration alone does not block effects"); check(d.removeBlock(base.asLong(),whipIndex),"clear registration");
            var whipHold=claim(d,hive,tip); check(!HiveMultipart.whipFunctional(l,base),"held whip tip pauses effect"); release(d,whipHold);
            removeDirect(l,tip); check(!HiveMultipart.whipFunctional(l,base),"damaged whip cannot act"); var whip=(ThornWhipBlockEntity)l.getBlockEntity(base); check(whip.bindEconomicIdentity(hive,UUID.randomUUID()),"physical whip identity");
            HiveMultipart.whipRemoved(l,tip,ModBlocks.THORN_WHIP_TIP.get().defaultBlockState(),air());
            check(l.getBlockState(base).is(ModBlocks.THORN_WHIP.get()),"bound whip preserved on tip break");
            l.testBlockEntities.put(base,new ThornWhipBlockEntity()); l.testUnloaded.add(base);
            HiveMultipart.whipRemoved(l,tip,ModBlocks.THORN_WHIP_TIP.get().defaultBlockState(),air());
            check(l.getBlockState(base).is(ModBlocks.THORN_WHIP.get()),"unloaded whip not touched"); l.testUnloaded.clear();
            HiveMultipart.whipRemoved(l,tip,ModBlocks.THORN_WHIP_TIP.get().defaultBlockState(),air());
            check(l.getBlockState(base).isAir(),"legacy whip cleans up");
            var legacyRoot=root.resolve("legacy"); var legacy=new ServerLevel(new MinecraftServer(legacyRoot),"legacy");
            var w=new BlockPos(5,64,5); var wt=w.above();
            legacy.testStates.put(w,ModBlocks.THORN_WHIP.get().defaultBlockState()); legacy.testBlockEntities.put(w,new ThornWhipBlockEntity());
            HiveMultipart.whipRemoved(legacy,wt,ModBlocks.THORN_WHIP_TIP.get().defaultBlockState(),air());
            check(legacy.getBlockState(w).isAir(),"uninitialized legacy world still cleans up");
            var missingRoot=root.resolve("missing"); Files.createDirectories(missingRoot.resolve("data"));
            Files.createFile(missingRoot.resolve("data/carnis_hive_economy_v6.initialized"));
            var missing=new ServerLevel(new MinecraftServer(missingRoot),"overworld");
            missing.testStates.put(w,ModBlocks.THORN_WHIP.get().defaultBlockState()); missing.testBlockEntities.put(w,new ThornWhipBlockEntity());
            check(!VerticalBuildFence.legacyWhipTipAllowed(missing,w),"automatic tip fails closed with missing treasury");
            missing.testStates.put(wt,ModBlocks.THORN_WHIP_TIP.get().defaultBlockState());
            check(!HiveMultipart.whipFunctional(missing,w),"effects fail closed with missing treasury"); removeDirect(missing,wt);
            HiveMultipart.whipRemoved(missing,wt,ModBlocks.THORN_WHIP_TIP.get().defaultBlockState(),air());
            check(missing.getBlockState(w).is(ModBlocks.THORN_WHIP.get()),"missing initialized treasury fails closed");
            System.out.println("HiveMultipartFenceTest: PASS (actual helper; stubbed world and simulated callbacks)");
        } finally { try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});} }
    }
}
