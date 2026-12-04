import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;
public final class BasinBuildEconomyTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    static void flesh(ServerLevel l, BlockPos p, int radius) {
        for (int x=-radius; x<=radius; x++) for (int z=-radius; z<=radius; z++) {
            var cell=p.offset(x,0,z); l.testStates.put(cell,ModBlocks.LIVING_FLESH.get().defaultBlockState());
            l.testBlockEntities.put(cell,new FleshTransitionBlockEntity());
        }
    }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("basin-build-");
        try {
            var level = new ServerLevel(new MinecraftServer(root), "overworld");
            Mob builder = new Mob(), foreign = new Mob(), unbound = new Mob();
            UUID seed = UUID.randomUUID(), other = UUID.randomUUID();
            check(HiveFocusGame.infect(level, seed, builder, new BlockPos(0,64,0)), "start");
            check(HiveFocusGame.infect(level, other, foreign, new BlockPos(100,64,0)), "other hive");
            var data = HiveEconomyStore.attachExisting(level); UUID hive = data.starter(seed).plan().hive(), otherHive=data.starter(other).plan().hive();
            var large = new BlockPos(-120,-20,-45); flesh(level,large,2); level.testBasinRadius=2;
            check(!BasinEconomy.mayBuildBasin(level,large,unbound,true), "no owner");
            var p=large.offset(-2,0,-2); level.testBlockEntities.remove(p);
            check(!BasinEconomy.mayBuildBasin(level,large,builder,true), "living flesh BE required");
            level.testBlockEntities.put(p,new FleshTransitionBlockEntity()); level.testUnloaded.add(p);
            check(!BasinEconomy.mayBuildBasin(level,large,builder,true), "unloaded cell denied"); level.testUnloaded.clear();
            level.testBlockEntities.put(p,new Object()); check(!BasinEconomy.mayBuildBasin(level,large,builder,true), "foreign BE denied");
            level.testBlockEntities.put(p,new FleshTransitionBlockEntity());
            check(BasinEconomy.mayBuildBasin(level,large,builder,true), "transition BEs allowed");
            var ticket = BasinEconomy.beginBasinBuild(level, large, builder, true);
            check(ticket != null && data.available(hive)==50 && data.held(hive)==100, "large costs 100");
            var saved=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat")); var plan=saved.spend(ticket.tx()).plan();
            check(plan.action()==HiveSpendJournal.Action.BUILD_BASIN_LARGE && plan.targetPosition()==large.asLong()
                    && plan.targetInstance().equals(ticket.instance()), "durable planned target");
            var positions=HiveSpendJournal.positions(plan); check(positions.length==25, "25 claimed cells");
            for (int x=-2;x<=2;x++) for (int z=-2;z<=2;z++) {
                long cell=large.offset(x,0,z).asLong();
                check(java.util.Arrays.stream(positions).anyMatch(c->c==cell), "correct negative footprint");
                var rival=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.INFECT_BLOCK,cell,UUID.randomUUID());
                check(data.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT && saved.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT, "footprint survives reload");
            }
            check(!BasinEconomy.startBasinBuild(level,large,foreign,ticket), "wrong builder");
            check(!BasinEconomy.startBasinBuild(new ServerLevel(level.getServer(),"elsewhere"),large,builder,ticket), "wrong level");
            level.testUnloaded.add(p); check(!BasinEconomy.startBasinBuild(level,large,builder,ticket), "preflight rechecked"); level.testUnloaded.clear();
            check(BasinEconomy.settleBasinBuild(level,large,ticket,false,true) && data.held(hive)==0, "pre-start refund");
            ticket=BasinEconomy.beginBasinBuild(level,large,builder,true);
            check(ticket!=null && BasinEconomy.startBasinBuild(level,large,builder,ticket), "start");
            check(!BasinEconomy.settleBasinBuild(level,large,ticket,false,true) && !BasinEconomy.startBasinBuild(level,large,builder,ticket), "post-start rollback never refunds");
            check(BasinEconomy.canReplaceBasinCell(level,large,p,ticket) && !BasinEconomy.canReplaceBasinCell(level,large,large.offset(3,0,0),ticket), "only footprint cells can be replaced");
            UUID intruder=UUID.randomUUID(); check(data.bindBlock(p.asLong(),intruder,otherHive,HiveOwnership.BlockKind.ORGAN), "callback claims a cell");
            check(!BasinEconomy.canReplaceBasinCell(level,large,p,ticket), "cannot overwrite newly indexed organ");
            check(data.removeBlock(p.asLong(),intruder), "remove simulated organ");
            check(!BasinEconomy.settleBasinBuild(level,large,ticket,true,false), "no commit without binding");
            // Stub supplies the result of the actual block and fluid mutations, which are not run here.
            var rim=large.offset(2,0,0); level.testStates.put(rim,ModBlocks.ACID_FLESH.get().defaultBlockState()); level.testBlockEntities.remove(rim);
            level.testBasinRadius=1; check(!BasinEconomy.bindBuiltBasin(level,large,builder,ticket), "wrong construction size rejected"); level.testBasinRadius=2;
            check(!BasinEconomy.bindBuiltBasin(level,large,foreign,ticket) && BasinEconomy.bindBuiltBasin(level,large,builder,ticket), "only builder binds planned anchor");
            check(BasinEconomy.settleBasinBuild(level,large,ticket,true,false) && !BasinEconomy.settleBasinBuild(level,large,ticket,true,false), "commit once");
            check(data.available(hive)==50 && data.held(hive)==0 && BasinEconomy.binding(level,large)!=null, "price and binding");
            saved=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(saved.spend(ticket.tx()).state()==HiveSpendJournal.State.COMMITTED, "commit persisted");
            var small=new BlockPos(20,64,0); flesh(level,small,1); level.testBasinRadius=1;
            check(!BasinEconomy.mayBuildBasin(level,small,builder,true), "insufficient for large");
            var retry=BasinEconomy.beginBasinBuild(level,small,builder,false); check(retry!=null, "small costs 50");
            var smallPlan=data.spend(retry.tx()).plan(); var smallCells=HiveSpendJournal.positions(smallPlan);
            check(smallCells.length==9, "nine small claims");
            for (int x=-1;x<=1;x++) for (int z=-1;z<=1;z++) {
                long cell=small.offset(x,0,z).asLong();
                check(java.util.Arrays.stream(smallCells).anyMatch(c->c==cell), "small footprint");
                var rival=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.INFECT_BLOCK,cell,UUID.randomUUID());
                check(data.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT, "small claims conflict");
            }
            try { HiveSpendJournal.Plan.initialPrice(UUID.randomUUID(),hive,HiveSpendJournal.Action.BUILD_BASIN_SMALL); throw new AssertionError("missing target accepted"); }
            catch (IllegalArgumentException expected) { }
            var underpriced=new HiveSpendJournal.Plan(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.BUILD_BASIN_SMALL,49,new BlockPos(140,64,0).asLong(),UUID.randomUUID());
            check(data.beginSpend(underpriced)==HiveSpendJournal.Result.CONFLICT, "discount rejected");
            check(BasinEconomy.startBasinBuild(level,small,builder,retry), "start small");
            level.testStates.put(small,ModBlocks.ACID_FLESH.get().defaultBlockState()); level.testBlockEntities.remove(small);
            check(!BasinEconomy.settleBasinBuild(level,small,retry,false,true) && data.held(hive)==50, "partial action hold remains");
            var next=new BlockPos(30,64,0); flesh(level,next,1); check(data.credit(hive,200), "fund despite pending");
            check(!BasinEconomy.mayBuildBasin(level,next,builder,false) && !BasinEconomy.mayBuildBasin(level,next,builder,true), "pending blocks both sizes");
            saved=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(saved.spend(retry.tx()).state()==HiveSpendJournal.State.HELD && saved.held(hive)==50, "pending durable");
            var otherSite=new BlockPos(120,64,0); flesh(level,otherSite,1);
            check(BasinEconomy.mayBuildBasin(level,otherSite,foreign,false), "different hive unaffected");
            byte[] old=Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat")); NbtIo.failWrites=true;
            try { check(BasinEconomy.beginBasinBuild(level,otherSite,foreign,false)==null, "failed prepare"); } finally { NbtIo.failWrites=false; }
            check(data.isWriteFailed() && java.util.Arrays.equals(old,Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat")))
                    && level.getBlockState(otherSite).is(ModBlocks.LIVING_FLESH.get()), "failed write quarantines before mutation");
            var root2=root.resolve("settlement"); Files.createDirectories(root2);
            var l2=new ServerLevel(new MinecraftServer(root2),"overworld"); var b2=new Mob(); UUID seed2=UUID.randomUUID();
            check(HiveFocusGame.infect(l2,seed2,b2,new BlockPos(0,64,0)), "settlement fixture hive");
            var d2=HiveEconomyStore.attachExisting(l2); UUID h2=d2.starter(seed2).plan().hive();
            var site2=new BlockPos(4,64,0); flesh(l2,site2,1); var t2=BasinEconomy.beginBasinBuild(l2,site2,b2,false);
            check(t2!=null && BasinEconomy.startBasinBuild(l2,site2,b2,t2), "settlement fixture start");
            var rim2=site2.offset(1,0,0); l2.testStates.put(rim2,ModBlocks.ACID_FLESH.get().defaultBlockState()); l2.testBlockEntities.remove(rim2);
            check(BasinEconomy.bindBuiltBasin(l2,site2,b2,t2), "settlement fixture bind"); NbtIo.failWrites=true;
            try { BasinEconomy.settleBasinBuild(l2,site2,t2,true,false); throw new AssertionError("settlement failure hidden"); }
            catch (IllegalStateException expected) { } finally { NbtIo.failWrites=false; }
            var disk2=HiveEconomyData.openExisting(root2.resolve("data/carnis_hive_economy_v6.dat"));
            check(d2.isWriteFailed() && disk2.spend(t2.tx()).state()==HiveSpendJournal.State.HELD && disk2.held(h2)==50
                    && l2.getBlockEntity(rim2) != null, "failed commit retains durable hold and quarantines world");
            System.out.println("BasinBuildEconomyTest: PASS (stubbed world, fake NBT, supplied terrain and callbacks)");
        } finally {
            NbtIo.failWrites=false;
            try (var paths=Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p2 -> {
                try { Files.deleteIfExists(p2); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
