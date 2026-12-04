import com.carnis.mod.block.entity.SentinelBeaconBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;
public final class SpireEconomyTest {
    static void check(boolean v, String message) { if (!v) throw new AssertionError(message); }
    static void site(ServerLevel l, BlockPos p) {
        l.testStates.put(p, ModBlocks.LIVING_FLESH.get().defaultBlockState());
        l.testBlockEntities.put(p, new com.carnis.mod.block.entity.FleshTransitionBlockEntity());
    }
    static SentinelBeaconBlockEntity place(ServerLevel l, BlockPos p) {
        l.testStates.put(p.offset(0,1,0), ModBlocks.SPIRE_FLESH.get().defaultBlockState());
        l.testStates.put(p.offset(0,2,0), ModBlocks.SPIRE_FLESH.get().defaultBlockState());
        var top = p.offset(0,3,0); l.testStates.put(top, ModBlocks.SENTINEL_SPIRE.get().defaultBlockState());
        var beacon = new SentinelBeaconBlockEntity(); l.testBlockEntities.put(top, beacon); return beacon;
    }
    static SentinelBeaconBlockEntity placePaid(ServerLevel l,BlockPos p,Mob builder,SpireEconomy.Ticket t) {
        SentinelBeaconBlockEntity beacon=null;
        for (int dy=1;dy<=3;dy++) {
            check(SpireEconomy.canPlacePart(l,p,builder,t,dy),"spire part precheck");
            var pos=p.offset(0,dy,0);
            l.testStates.put(pos,dy==3 ? ModBlocks.SENTINEL_SPIRE.get().defaultBlockState() : ModBlocks.SPIRE_FLESH.get().defaultBlockState());
            if (dy==3) { beacon=new SentinelBeaconBlockEntity(); l.testBlockEntities.put(pos,beacon); }
            check(SpireEconomy.acceptPart(l,p,builder,t,dy),"spire part accepted");
        }
        return beacon;
    }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("spire-economy-");
        try {
            var level = new ServerLevel(new MinecraftServer(root), "overworld"); Mob builder = new Mob(), other = new Mob(), unbound = new Mob();
            UUID seed = UUID.randomUUID(), seed2 = UUID.randomUUID();
            check(HiveFocusGame.infect(level, seed, builder, new BlockPos(0,64,0)), "first focus");
            check(HiveFocusGame.infect(level, seed2, other, new BlockPos(100,64,0)), "second focus");
            var data = HiveEconomyStore.attachExisting(level); UUID hive = data.starter(seed).plan().hive(), otherHive = data.starter(seed2).plan().hive();
            check(data.credit(hive, 500), "fund");
            var support = new BlockPos(-17,-20,-35); var top = support.offset(0,3,0); site(level, support);
            check(!SpireEconomy.mayBuild(level,support,unbound), "unbound rejected");
            var flesh = level.testBlockEntities.remove(support);
            check(!SpireEconomy.mayBuild(level,support,builder), "missing living flesh transition BE rejected");
            level.testBlockEntities.put(support, flesh);
            level.testUnloaded.add(support.offset(0,2,0));
            check(!SpireEconomy.mayBuild(level,support,builder), "unloaded cell"); level.testUnloaded.clear();
            level.testStates.put(support.offset(0,1,0), ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(!SpireEconomy.mayBuild(level,support,builder), "obstruction"); level.testStates.remove(support.offset(0,1,0));
            level.testBlockEntities.put(top, new Object()); check(!SpireEconomy.mayBuild(level,support,builder), "existing block entity"); level.testBlockEntities.remove(top);
            var rivalClaim = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), otherHive, HiveSpendJournal.Action.INFECT_BLOCK, support.offset(0,1,0).asLong(), UUID.randomUUID());
            check(data.beginSpend(rivalClaim) == HiveSpendJournal.Result.APPLIED && !SpireEconomy.mayBuild(level,support,builder), "claimed cell skipped by scheduler");
            check(data.settleSpend(rivalClaim.transaction(), HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT) == HiveSpendJournal.Result.APPLIED, "release rival claim");
            var first = SpireEconomy.begin(level, support, builder); check(first != null && data.held(hive) == 100, "hold 100");
            var disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            var plan = disk.spend(first.tx()).plan();
            check(plan.action() == HiveSpendJournal.Action.BUILD_SPIRE && plan.targetPosition() == support.asLong() && plan.cost() == 100 && plan.targetInstance() != null, "durable planned top identity");
            var cells = HiveSpendJournal.positions(plan); check(cells.length == 4, "four cells");
            for (int dy = 0; dy <= 3; dy++) check(cells[dy] == support.offset(0,dy,0).asLong(), "negative-coordinate claim");
            var discounted = new HiveSpendJournal.Plan(UUID.randomUUID(), hive, HiveSpendJournal.Action.BUILD_SPIRE, 99, support.asLong(), UUID.randomUUID());
            check(data.beginSpend(discounted) == HiveSpendJournal.Result.CONFLICT, "price cannot be discounted");
            try { HiveSpendJournal.Plan.initialPrice(UUID.randomUUID(), hive, HiveSpendJournal.Action.BUILD_SPIRE); throw new AssertionError("missing target accepted"); }
            catch (IllegalArgumentException expected) { }
            for (int dy = 0; dy <= 3; dy++) {
                var competing = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), otherHive, HiveSpendJournal.Action.INFECT_BLOCK, support.offset(0,dy,0).asLong(), UUID.randomUUID());
                check(data.beginSpend(competing) == HiveSpendJournal.Result.CONFLICT && disk.beginSpend(competing) == HiveSpendJournal.Result.CONFLICT, "claims survive reload");
            }
            check(!SpireEconomy.start(level,support,other,first), "wrong builder");
            var wrongWorld = new ServerLevel(level.getServer(), "other");
            check(!SpireEconomy.start(wrongWorld,support,builder,first), "wrong world");
            level.testStates.put(support.offset(0,1,0), ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(!SpireEconomy.start(level,support,builder,first) && SpireEconomy.cancelBeforeStart(level,support,first)
                    && data.held(hive) == 0, "pre-action failure refunded");
            level.testStates.remove(support.offset(0,1,0));
            var ticket = SpireEconomy.begin(level,support,builder); check(ticket != null && SpireEconomy.start(level,support,builder,ticket), "start");
            check(!SpireEconomy.start(level,support,builder,ticket) && !SpireEconomy.cancelBeforeStart(level,support,ticket), "no refund once action started");
            check(SpireEconomy.canPlacePart(level,support,builder,ticket,1),"first precheck");
            var firstCell=support.offset(0,1,0); var firstState=ModBlocks.SPIRE_FLESH.get().defaultBlockState();
            level.testStates.put(firstCell,firstState); check(SpireEconomy.acceptPart(level,support,builder,ticket,1),"first accepted");
            level.testStates.put(top,ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(!SpireEconomy.canPlacePart(level,support,builder,ticket,2),"callback obstructed future top"); level.testStates.remove(top);
            level.testStates.put(firstCell,new BlockState());
            check(!SpireEconomy.canPlacePart(level,support,builder,ticket,2),"previous trunk damaged"); level.testStates.put(firstCell,firstState);
            check(SpireEconomy.canPlacePart(level,support,builder,ticket,2),"second precheck");
            var middle=support.offset(0,2,0); var middleState=ModBlocks.SPIRE_FLESH.get().defaultBlockState();
            level.testStates.put(middle,middleState); check(SpireEconomy.acceptPart(level,support,builder,ticket,2),"second accepted");
            check(!SpireEconomy.bindBuilt(level,support,builder,ticket) && !SpireEconomy.finish(level,support,builder,ticket),"incomplete cannot bind or settle");
            check(SpireEconomy.canPlacePart(level,support,builder,ticket,3),"top precheck");
            level.testStates.put(top,ModBlocks.SENTINEL_SPIRE.get().defaultBlockState()); var spire=new SentinelBeaconBlockEntity(); level.testBlockEntities.put(top,spire);
            check(SpireEconomy.acceptPart(level,support,builder,ticket,3),"top accepted");
            level.testBlockEntities.put(top,new SentinelBeaconBlockEntity());
            check(!SpireEconomy.bindBuilt(level,support,builder,ticket),"post-placement top replacement rejected"); level.testBlockEntities.put(top,spire);
            check(!SpireEconomy.bindBuilt(level,support,other,ticket), "wrong builder cannot bind");
            check(SpireEconomy.bindBuilt(level,support,builder,ticket), "bind complete spire");
            check(spire.economicInstanceId().equals(data.spend(ticket.tx()).plan().targetInstance()) && hive.equals(spire.economicHiveId()), "planned physical ID");
            var cloned=new SentinelBeaconBlockEntity(); check(cloned.bindEconomicIdentity(hive,spire.economicInstanceId()),"copy planned IDs"); level.testBlockEntities.put(top,cloned);
            check(!SpireEconomy.finish(level,support,builder,ticket),"same-ID different top cannot finish"); level.testBlockEntities.put(top,spire);
            check(SpireEconomy.finish(level,support,builder,ticket) && !SpireEconomy.finish(level,support,builder,ticket)
                    && data.held(hive) == 0 && data.available(hive) == 550, "charged once");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(ticket.tx()).state() == HiveSpendJournal.State.COMMITTED && disk.block(top.asLong()).instance().equals(spire.economicInstanceId()), "committed journal and registry");
            check(SpireEconomy.binding(level,top) != null, "complete binding");
            level.testStates.put(support.offset(0,1,0), new BlockState()); check(SpireEconomy.binding(level,top) == null, "broken shape inactive");
            level.testStates.put(support.offset(0,1,0), ModBlocks.SPIRE_FLESH.get().defaultBlockState());
            var replacement = new SentinelBeaconBlockEntity(); level.testBlockEntities.put(top,replacement);
            check(SpireEconomy.binding(level,top) == null, "fresh top does not inherit old identity");
            SpireEconomy.removed(level,top); check(data.block(top.asLong()) != null, "unbound replacement cannot delete record");
            level.testBlockEntities.put(top,spire); SpireEconomy.removed(level,top); check(data.block(top.asLong()) == null, "matching removal clears registry");
            var pendingPos = new BlockPos(20,64,0); site(level,pendingPos);
            var pending = SpireEconomy.begin(level,pendingPos,builder); check(pending != null && SpireEconomy.start(level,pendingPos,builder,pending), "pending action");
            var future=pendingPos.above(3);
            check(SpireEconomy.canPlacePart(level,pendingPos,builder,pending,1),"pending part precheck");
            level.testSetHook=()->level.testStates.put(future,ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(level.setBlockAndUpdate(pendingPos.above(),ModBlocks.SPIRE_FLESH.get().defaultBlockState()),"first set with callback"); level.testSetHook=null;
            check(!SpireEconomy.acceptPart(level,pendingPos,builder,pending,1)
                    && !SpireEconomy.canPlacePart(level,pendingPos,builder,pending,2)
                    && level.getBlockState(future).is(ModBlocks.NERVE_PILLAR.get()),"future replacement untouched");
            check(!SpireEconomy.cancelBeforeStart(level,pendingPos,pending) && data.held(hive) == 100, "partial attempt retains hold");
            var another = new BlockPos(30,64,0); site(level,another);
            check(!SpireEconomy.mayBuild(level,another,builder) && SpireEconomy.begin(level,another,builder) == null, "same hive pending cannot retry elsewhere");
            var otherPos = new BlockPos(130,64,0); site(level,otherPos);
            check(SpireEconomy.mayBuild(level,otherPos,other), "other hive not blocked");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(pending.tx()).state() == HiveSpendJournal.State.HELD && disk.hasPendingSpend(hive,HiveSpendJournal.Action.BUILD_SPIRE), "pending durable");
            UUID poorTx = UUID.randomUUID();
            check(data.tryReserve(otherHive, poorTx, 60, TreasuryLedger.Priority.GROWTH) && data.commit(poorTx), "reduce other balance");
            var last = new BlockPos(150,64,0); site(level,last);
            check(!SpireEconomy.mayBuild(level,last,other) && SpireEconomy.begin(level,last,other) == null, "insufficient funds");
            check(data.credit(otherHive, 60), "restore other balance");
            byte[] previous = Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat"));
            NbtIo.failWrites = true;
            try { check(SpireEconomy.begin(level,last,other) == null, "prepare failure denies action"); } finally { NbtIo.failWrites = false; }
            check(data.isWriteFailed() && java.util.Arrays.equals(previous,Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat")))
                    && level.getBlockState(last.offset(0,1,0)).isAir(), "write failure quarantines before change");
            var root2 = root.resolve("failed-settle"); Files.createDirectories(root2);
            var level2 = new ServerLevel(new MinecraftServer(root2), "overworld"); Mob builder2 = new Mob(); UUID seed3 = UUID.randomUUID();
            check(HiveFocusGame.infect(level2, seed3, builder2, new BlockPos(0,64,0)), "new world starter");
            var data2 = HiveEconomyStore.attachExisting(level2); UUID hive2 = data2.starter(seed3).plan().hive();
            var site2 = new BlockPos(5,64,0); site(level2,site2);
            var t2 = SpireEconomy.begin(level2,site2,builder2); check(t2 != null && SpireEconomy.start(level2,site2,builder2,t2), "second world start");
            placePaid(level2,site2,builder2,t2); check(SpireEconomy.bindBuilt(level2,site2,builder2,t2), "second world bind");
            NbtIo.failWrites = true;
            try { SpireEconomy.finish(level2,site2,builder2,t2); throw new AssertionError("finish failure hidden"); }
            catch (IllegalStateException expected) { } finally { NbtIo.failWrites = false; }
            var disk2 = HiveEconomyData.openExisting(root2.resolve("data/carnis_hive_economy_v6.dat"));
            check(data2.isWriteFailed() && disk2.spend(t2.tx()).state() == HiveSpendJournal.State.HELD
                    && disk2.held(hive2) == 100 && level2.getBlockState(site2.offset(0,3,0)).is(ModBlocks.SENTINEL_SPIRE.get()), "failed finish leaves durable hold");
            System.out.println("SpireEconomyTest: PASS (fake NBT, stubbed world and callback outcomes)");
        } finally {
            NbtIo.failWrites = false;
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
