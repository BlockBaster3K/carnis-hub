import com.carnis.mod.block.entity.*;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;
public final class BloomerEconomyTest {
    static void check(boolean v,String m) { if (!v) throw new AssertionError(m); }
    static void site(ServerLevel l,BlockPos p) {
        var support=p.offset(0,-1,0);
        l.testStates.put(support,ModBlocks.LIVING_FLESH.get().defaultBlockState()); l.testBlockEntities.put(support,new FleshTransitionBlockEntity());
        l.testStates.put(p,ModBlocks.SPORE_SPROUT.get().defaultBlockState()); l.testBlockEntities.put(p,new SporeSproutBlockEntity());
    }
    static SporeBloomerBlockEntity place(ServerLevel l,BlockPos p) {
        l.testStates.put(p,ModBlocks.SPORE_BLOOMER.get().defaultBlockState());
        var b=new SporeBloomerBlockEntity(); l.testBlockEntities.put(p,b); return b;
    }
    public static void main(String[] args) throws Exception {
        var root=Files.createTempDirectory("bloomer-economy-");
        try {
            var level=new ServerLevel(new MinecraftServer(root),"overworld"); Mob builder=new Mob(), other=new Mob(), unbound=new Mob();
            UUID seed=UUID.randomUUID(), seed2=UUID.randomUUID();
            check(HiveFocusGame.infect(level,seed,builder,new BlockPos(0,64,0)),"first hive");
            check(HiveFocusGame.infect(level,seed2,other,new BlockPos(100,64,0)),"second hive");
            var data=HiveEconomyStore.attachExisting(level); UUID hive=data.starter(seed).plan().hive(), otherHive=data.starter(seed2).plan().hive();
            check(data.credit(hive,300),"fund hive");
            var pos=new BlockPos(-180,-20,-35); var support=pos.offset(0,-1,0); var top=pos.offset(0,3,0); site(level,pos);
            check(!BloomerEconomy.mayBuild(level,pos,unbound),"unbound rejected");
            var sprout=level.testBlockEntities.remove(pos); check(!BloomerEconomy.mayBuild(level,pos,builder),"missing sprout BE"); level.testBlockEntities.put(pos,sprout);
            var flesh=level.testBlockEntities.remove(support); check(!BloomerEconomy.mayBuild(level,pos,builder),"missing support BE"); level.testBlockEntities.put(support,flesh);
            level.testUnloaded.add(top); check(!BloomerEconomy.mayBuild(level,pos,builder),"unloaded overhead"); level.testUnloaded.clear();
            level.testStates.put(top,ModBlocks.NERVE_PILLAR.get().defaultBlockState()); check(!BloomerEconomy.mayBuild(level,pos,builder),"obstructed overhead"); level.testStates.remove(top);
            level.testBlockEntities.put(top,new Object()); check(!BloomerEconomy.mayBuild(level,pos,builder),"overhead BE rejected"); level.testBlockEntities.remove(top);
            var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.INFECT_BLOCK,top.asLong(),UUID.randomUUID());
            check(data.beginSpend(claim)==HiveSpendJournal.Result.APPLIED && !BloomerEconomy.mayBuild(level,pos,builder),"existing claim skipped");
            check(data.settleSpend(claim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release claim");
            var first=BloomerEconomy.begin(level,pos,builder); check(first!=null && data.held(hive)==100 && data.available(hive)==350,"durable hold 100");
            var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat")); var plan=disk.spend(first.tx()).plan();
            check(plan.action()==HiveSpendJournal.Action.BUILD_BLOOMER && plan.cost()==100 && plan.targetPosition()==pos.asLong()
                    && plan.targetInstance()!=null && plan.hive().equals(hive),"planned position and identity");
            var cells=HiveSpendJournal.positions(plan); check(cells.length==5,"support, sprout and three overhead cells claimed");
            for (int dy=-1;dy<=3;dy++) {
                long cell=pos.offset(0,dy,0).asLong(); check(cells[dy+1]==cell,"negative coordinate footprint");
                var rival=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.INFECT_BLOCK,cell,UUID.randomUUID());
                check(data.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT && disk.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT,"claim survives reload");
            }
            var discounted=new HiveSpendJournal.Plan(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.BUILD_BLOOMER,99,new BlockPos(200,64,0).asLong(),UUID.randomUUID());
            check(data.beginSpend(discounted)==HiveSpendJournal.Result.CONFLICT,"cannot discount");
            try { HiveSpendJournal.Plan.initialPrice(UUID.randomUUID(),hive,HiveSpendJournal.Action.BUILD_BLOOMER); throw new AssertionError("missing target accepted"); }
            catch (IllegalArgumentException expected) { }
            check(!BloomerEconomy.start(level,pos,other,first) && !BloomerEconomy.start(new ServerLevel(level.getServer(),"other"),pos,builder,first),"builder and world identity");
            level.testUnloaded.add(top); check(!BloomerEconomy.start(level,pos,builder,first),"preflight rechecked"); level.testUnloaded.clear();
            check(BloomerEconomy.cancelBeforeStart(level,pos,first) && !BloomerEconomy.cancelBeforeStart(level,pos,first) && data.held(hive)==0,"pre-start refund once");
            var t=BloomerEconomy.begin(level,pos,builder); check(t!=null && BloomerEconomy.start(level,pos,builder,t),"start");
            check(!BloomerEconomy.cancelBeforeStart(level,pos,t) && !BloomerEconomy.start(level,pos,builder,t),"never refund after starting");
            var bloomer=place(level,pos);
            level.testStates.put(top,ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(!BloomerEconomy.bindBuilt(level,pos,builder,t) && !BloomerEconomy.finish(level,pos,builder,t),"changed clearance prevents commit"); level.testStates.remove(top);
            check(!BloomerEconomy.bindBuilt(level,pos,other,t) && BloomerEconomy.bindBuilt(level,pos,builder,t),"same builder binds");
            check(bloomer.economicInstanceId().equals(data.spend(t.tx()).plan().targetInstance()) && hive.equals(bloomer.economicHiveId()),"planned BE identity");
            check(HiveAlarmEconomy.organSource(level,pos)==null,"unsettled organ cannot raise alarm despite bound NBT");
            level.testStates.put(top,ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(!BloomerEconomy.finish(level,pos,builder,t) && data.held(hive)==100,"clearance rechecked after binding"); level.testStates.remove(top);
            check(BloomerEconomy.finish(level,pos,builder,t) && !BloomerEconomy.finish(level,pos,builder,t) && data.available(hive)==350 && data.held(hive)==0,"commit once");
            disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(t.tx()).state()==HiveSpendJournal.State.COMMITTED && disk.block(pos.asLong()).instance().equals(bloomer.economicInstanceId()),"identity and settlement persisted");
            check(BloomerEconomy.binding(level,pos)!=null,"physical binding");
            check(HiveAlarmEconomy.organSource(level,pos)!=null,"committed bloomer can be alarm source");
            level.testStates.put(top,ModBlocks.NERVE_PILLAR.get().defaultBlockState()); check(BloomerEconomy.binding(level,pos)!=null,"later clearance change does not erase identity");
            level.testUnloaded.add(pos); check(BloomerEconomy.binding(level,pos)==null,"unloaded not verified"); level.testUnloaded.clear();
            var replacement=new SporeBloomerBlockEntity(); level.testBlockEntities.put(pos,replacement);
            check(BloomerEconomy.binding(level,pos)==null,"replacement cannot inherit"); BloomerEconomy.removed(level,pos);
            check(data.block(pos.asLong())!=null,"replacement removal does not unregister");
            level.testBlockEntities.put(pos,bloomer); BloomerEconomy.removed(level,pos); check(data.block(pos.asLong())==null,"matching removal");
            var pendingPos=new BlockPos(20,64,0); site(level,pendingPos);
            var pending=BloomerEconomy.begin(level,pendingPos,builder); check(pending!=null && BloomerEconomy.start(level,pendingPos,builder,pending),"next start");
            level.testStates.remove(pendingPos); level.testBlockEntities.remove(pendingPos);
            check(!BloomerEconomy.cancelBeforeStart(level,pendingPos,pending) && data.held(hive)==100,"unknown holds");
            var another=new BlockPos(30,64,0); site(level,another);
            check(!BloomerEconomy.mayBuild(level,another,builder) && BloomerEconomy.begin(level,another,builder)==null,"pending blocks same hive");
            var foreignPos=new BlockPos(130,64,0); site(level,foreignPos); check(BloomerEconomy.mayBuild(level,foreignPos,other),"other hive allowed");
            disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(pending.tx()).state()==HiveSpendJournal.State.HELD && disk.hasPendingSpend(hive,HiveSpendJournal.Action.BUILD_BLOOMER),"pending survives reload");
            UUID drain=UUID.randomUUID(); check(data.tryReserve(otherHive,drain,51,TreasuryLedger.Priority.GROWTH) && data.commit(drain),"reduce balance");
            check(!BloomerEconomy.mayBuild(level,foreignPos,other),"insufficient funds"); check(data.credit(otherHive,51),"restore");
            byte[] previous=Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat")); NbtIo.failWrites=true;
            try { check(BloomerEconomy.begin(level,foreignPos,other)==null,"failed prepare"); } finally { NbtIo.failWrites=false; }
            check(data.isWriteFailed() && java.util.Arrays.equals(previous,Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat")))
                    && level.getBlockState(foreignPos).is(ModBlocks.SPORE_SPROUT.get()),"quarantine before mutation");
            var root2=root.resolve("settle"); Files.createDirectories(root2); var l2=new ServerLevel(new MinecraftServer(root2),"overworld");
            var b2=new Mob(); UUID seed3=UUID.randomUUID(); check(HiveFocusGame.infect(l2,seed3,b2,new BlockPos(0,64,0)),"settlement world");
            var d2=HiveEconomyStore.attachExisting(l2); UUID h2=d2.starter(seed3).plan().hive(); var p2=new BlockPos(5,64,0); site(l2,p2);
            var t2=BloomerEconomy.begin(l2,p2,b2); check(t2!=null && BloomerEconomy.start(l2,p2,b2,t2),"second start");
            place(l2,p2); check(BloomerEconomy.bindBuilt(l2,p2,b2,t2),"second bind"); NbtIo.failWrites=true;
            try { BloomerEconomy.finish(l2,p2,b2,t2); throw new AssertionError("settlement failure hidden"); }
            catch (IllegalStateException expected) { } finally { NbtIo.failWrites=false; }
            var disk2=HiveEconomyData.openExisting(root2.resolve("data/carnis_hive_economy_v6.dat"));
            check(d2.isWriteFailed() && disk2.spend(t2.tx()).state()==HiveSpendJournal.State.HELD && disk2.held(h2)==100
                    && l2.getBlockState(p2).is(ModBlocks.SPORE_BLOOMER.get()),"settlement failure retains durable hold");
            System.out.println("BloomerEconomyTest: PASS (stubbed world and fake NBT; supplied callback outcomes)");
        } finally {
            NbtIo.failWrites=false;
            try (var paths=Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
