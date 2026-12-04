import com.carnis.mod.block.entity.ThornWhipBlockEntity;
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
public final class WhipEconomyTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    static void site(ServerLevel l, BlockPos p) {
        l.testStates.put(p, ModBlocks.LIVING_FLESH.get().defaultBlockState());
        l.testBlockEntities.put(p, new com.carnis.mod.block.entity.FleshTransitionBlockEntity());
    }
    static ThornWhipBlockEntity place(ServerLevel l, BlockPos support, boolean tip) {
        var base = support.offset(0,1,0); l.testStates.put(base, ModBlocks.THORN_WHIP.get().defaultBlockState());
        var whip = new ThornWhipBlockEntity(); l.testBlockEntities.put(base, whip);
        if (tip) l.testStates.put(support.offset(0,2,0), ModBlocks.THORN_WHIP_TIP.get().defaultBlockState());
        return whip;
    }
    static ThornWhipBlockEntity placePaid(ServerLevel l,BlockPos p,Mob builder,WhipEconomy.Ticket t) {
        check(WhipEconomy.canPlacePart(l,p,builder,t,1),"base precheck");
        var whip=place(l,p,false); check(WhipEconomy.acceptPart(l,p,builder,t,1),"base accepted");
        check(WhipEconomy.canPlacePart(l,p,builder,t,2),"tip precheck");
        l.testStates.put(p.offset(0,2,0),ModBlocks.THORN_WHIP_TIP.get().defaultBlockState());
        check(WhipEconomy.acceptPart(l,p,builder,t,2),"tip accepted"); return whip;
    }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("whip-economy-");
        try {
            var level = new ServerLevel(new MinecraftServer(root), "overworld"); Mob builder = new Mob(), other = new Mob(), unbound = new Mob();
            UUID seed = UUID.randomUUID(), seed2 = UUID.randomUUID();
            check(HiveFocusGame.infect(level,seed,builder,new BlockPos(0,64,0)), "first hive");
            check(HiveFocusGame.infect(level,seed2,other,new BlockPos(100,64,0)), "other hive");
            var data = HiveEconomyStore.attachExisting(level); UUID hive = data.starter(seed).plan().hive(), otherHive = data.starter(seed2).plan().hive();
            check(data.credit(hive,300), "fund");
            var support = new BlockPos(-170,-20,-35); var base = support.offset(0,1,0); var tip = support.offset(0,2,0); site(level,support);
            check(!WhipEconomy.mayBuild(level,support,unbound), "unbound denied");
            Object flesh = level.testBlockEntities.remove(support);
            check(!WhipEconomy.mayBuild(level,support,builder), "missing flesh transition BE"); level.testBlockEntities.put(support,flesh);
            level.testUnloaded.add(tip); check(!WhipEconomy.mayBuild(level,support,builder), "unloaded tip"); level.testUnloaded.clear();
            level.testStates.put(tip, ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(!WhipEconomy.mayBuild(level,support,builder), "obstruction"); level.testStates.remove(tip);
            level.testBlockEntities.put(base,new Object()); check(!WhipEconomy.mayBuild(level,support,builder), "occupied base BE"); level.testBlockEntities.remove(base);
            var rivalClaim = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), otherHive, HiveSpendJournal.Action.INFECT_BLOCK, support.offset(0,1,0).asLong(), UUID.randomUUID());
            check(data.beginSpend(rivalClaim) == HiveSpendJournal.Result.APPLIED && !WhipEconomy.mayBuild(level,support,builder), "claimed cell skipped by scheduler");
            check(data.settleSpend(rivalClaim.transaction(), HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT) == HiveSpendJournal.Result.APPLIED, "release rival claim");
            var adjacentClaim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.INFECT_BLOCK,tip.offset(1,0,0).asLong(),UUID.randomUUID());
            check(data.beginSpend(adjacentClaim)==HiveSpendJournal.Result.APPLIED && !WhipEconomy.mayBuild(level,support,builder),"adjacent claim blocks construction callbacks");
            check(data.settleSpend(adjacentClaim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release adjacent claim");
            var first = WhipEconomy.begin(level,support,builder); check(first != null && data.held(hive) == 50, "hold 50");
            var disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat")); var plan = disk.spend(first.tx()).plan();
            check(plan.action() == HiveSpendJournal.Action.BUILD_WHIP && plan.cost() == 50 && plan.hive().equals(hive)
                    && plan.targetPosition() == support.asLong() && plan.targetInstance() != null, "durable source and planned base ID");
            long[] cells = HiveSpendJournal.positions(plan); check(cells.length == 3, "three claimed cells");
            for (int dy = 0; dy <= 2; dy++) {
                check(cells[dy] == support.offset(0,dy,0).asLong(), "negative coordinate claim");
                var rival = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), otherHive, HiveSpendJournal.Action.INFECT_BLOCK, cells[dy], UUID.randomUUID());
                check(data.beginSpend(rival) == HiveSpendJournal.Result.CONFLICT && disk.beginSpend(rival) == HiveSpendJournal.Result.CONFLICT, "claim survives reload");
            }
            var spire = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.BUILD_SPIRE,support.asLong(),UUID.randomUUID());
            check(data.beginSpend(spire) == HiveSpendJournal.Result.CONFLICT, "whip and spire cannot overlap");
            var discount = new HiveSpendJournal.Plan(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.BUILD_WHIP,49,new BlockPos(110,64,0).asLong(),UUID.randomUUID());
            check(data.beginSpend(discount) == HiveSpendJournal.Result.CONFLICT, "discount denied");
            try { HiveSpendJournal.Plan.initialPrice(UUID.randomUUID(),hive,HiveSpendJournal.Action.BUILD_WHIP); throw new AssertionError("missing target accepted"); }
            catch (IllegalArgumentException expected) { }
            check(!WhipEconomy.start(level,support,other,first), "different builder rejected");
            check(!WhipEconomy.start(new ServerLevel(level.getServer(),"other"),support,builder,first), "different world rejected");
            level.testStates.put(tip,ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(!WhipEconomy.start(level,support,builder,first) && WhipEconomy.cancelBeforeStart(level,support,first)
                    && data.held(hive) == 0, "changed preflight refunded before action"); level.testStates.remove(tip);
            check(VerticalBuildFence.legacyWhipTipAllowed(level,base)==false, "no base for legacy tip");
            check(!VerticalBuildFence.whipTipSuppressed(level,base), "scope initially off");
            try { VerticalBuildFence.withManualWhipTip(level,base,()-> {
                check(VerticalBuildFence.whipTipSuppressed(level,base) && !VerticalBuildFence.whipTipSuppressed(level,tip),"scope limited to base");
                VerticalBuildFence.withManualWhipTip(level,tip,()->{check(VerticalBuildFence.whipTipSuppressed(level,base),"nested scope");return true;});
                throw new IllegalStateException("injected");
            }); } catch (IllegalStateException expected) { }
            check(!VerticalBuildFence.whipTipSuppressed(level,base),"scope cleaned on exception");
            level.testStates.put(base,ModBlocks.THORN_WHIP.get().defaultBlockState());
            level.testBlockEntities.put(base,new ThornWhipBlockEntity());
            check(VerticalBuildFence.legacyWhipTipAllowed(level,base),"unclaimed legacy automatic tip");
            var tipClaim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.INFECT_BLOCK,tip.asLong(),UUID.randomUUID());
            check(data.beginSpend(tipClaim)==HiveSpendJournal.Result.APPLIED && !VerticalBuildFence.legacyWhipTipAllowed(level,base),"legacy tip respects claim");
            check(data.settleSpend(tipClaim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release legacy tip claim");
            level.testStates.remove(base);level.testBlockEntities.remove(base);
            var t = WhipEconomy.begin(level,support,builder); check(t != null && WhipEconomy.start(level,support,builder,t), "start action");
            check(!WhipEconomy.cancelBeforeStart(level,support,t) && !WhipEconomy.start(level,support,builder,t), "cannot refund after action begins");
            var racing=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.INFECT_BLOCK,tip.offset(1,0,0).asLong(),UUID.randomUUID());
            check(data.beginSpend(racing)==HiveSpendJournal.Result.APPLIED && !WhipEconomy.canPlacePart(level,support,builder,t,1),"new neighbouring hold stops action");
            check(data.settleSpend(racing.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release racing hold");
            check(WhipEconomy.canPlacePart(level,support,builder,t,1),"base precheck");
            var whip = place(level,support,false);
            check(!VerticalBuildFence.legacyWhipTipAllowed(level,base),"legacy callback cannot use held tip");
            check(WhipEconomy.acceptPart(level,support,builder,t,1),"base accepted");
            check(!WhipEconomy.bindBuilt(level,support,builder,t) && !WhipEconomy.finish(level,support,builder,t), "missing tip prevents commit");
            level.testStates.put(tip,ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(!WhipEconomy.canPlacePart(level,support,builder,t,2),"future cell replaced by callback"); level.testStates.remove(tip);
            var swapped=new ThornWhipBlockEntity(); level.testBlockEntities.put(base,swapped);
            check(!WhipEconomy.canPlacePart(level,support,builder,t,2),"base BE replacement rejected"); level.testBlockEntities.put(base,whip);
            level.testBlockEntities.put(support,new com.carnis.mod.block.entity.FleshTransitionBlockEntity());
            check(!WhipEconomy.canPlacePart(level,support,builder,t,2),"support BE replacement stops next step"); level.testBlockEntities.put(support,flesh);
            check(WhipEconomy.canPlacePart(level,support,builder,t,2),"tip precheck");
            level.testStates.put(tip,ModBlocks.THORN_WHIP_TIP.get().defaultBlockState());
            check(WhipEconomy.acceptPart(level,support,builder,t,2),"tip accepted");
            check(!WhipEconomy.bindBuilt(level,support,other,t) && WhipEconomy.bindBuilt(level,support,builder,t), "bind same builder only");
            check(whip.economicInstanceId().equals(data.spend(t.tx()).plan().targetInstance()) && hive.equals(whip.economicHiveId()), "planned physical base identity");
            var cloned=new ThornWhipBlockEntity(); check(cloned.bindEconomicIdentity(hive,whip.economicInstanceId()),"copy bound IDs"); level.testBlockEntities.put(base,cloned);
            check(!WhipEconomy.finish(level,support,builder,t),"same-ID different base entity cannot finish"); level.testBlockEntities.put(base,whip);
            check(WhipEconomy.finish(level,support,builder,t) && !WhipEconomy.finish(level,support,builder,t)
                    && data.available(hive) == 400 && data.held(hive) == 0, "committed once");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(t.tx()).state() == HiveSpendJournal.State.COMMITTED && disk.block(base.asLong()).instance().equals(whip.economicInstanceId()), "commit persisted");
            check(WhipEconomy.binding(level,base) != null, "complete binding");
            level.testStates.put(tip,new BlockState()); check(WhipEconomy.binding(level,base) == null, "missing tip detected");
            level.testStates.put(tip,ModBlocks.THORN_WHIP_TIP.get().defaultBlockState());
            var fresh = new ThornWhipBlockEntity(); level.testBlockEntities.put(base,fresh);
            check(WhipEconomy.binding(level,base) == null, "replacement not inherited"); WhipEconomy.removed(level,base);
            check(data.block(base.asLong()) != null, "unbound replacement cannot remove registry");
            level.testBlockEntities.put(base,whip); WhipEconomy.removed(level,base); check(data.block(base.asLong()) == null, "matching removal");
            var pendingPos = new BlockPos(20,64,0); site(level,pendingPos);
            var pending = WhipEconomy.begin(level,pendingPos,builder); check(pending != null && WhipEconomy.start(level,pendingPos,builder,pending), "next action");
            var pendingTip=pendingPos.offset(0,2,0);
            check(WhipEconomy.canPlacePart(level,pendingPos,builder,pending,1),"pending base precheck");
            level.testSetHook=()->level.testStates.put(pendingTip,ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(VerticalBuildFence.withManualWhipTip(level,pendingPos.above(),()->level.setBlockAndUpdate(pendingPos.above(),ModBlocks.THORN_WHIP.get().defaultBlockState())),"base set with callback");
            level.testSetHook=null;
            check(!WhipEconomy.acceptPart(level,pendingPos,builder,pending,1)
                    && !WhipEconomy.canPlacePart(level,pendingPos,builder,pending,2)
                    && level.getBlockState(pendingTip).is(ModBlocks.NERVE_PILLAR.get()),"callback replacement not overwritten");
            check(!WhipEconomy.cancelBeforeStart(level,pendingPos,pending) && data.held(hive) == 50, "partial action held");
            var newPos = new BlockPos(30,64,0); site(level,newPos);
            check(!WhipEconomy.mayBuild(level,newPos,builder) && WhipEconomy.begin(level,newPos,builder) == null, "pending blocks other whip in hive");
            var otherPos = new BlockPos(130,64,0); site(level,otherPos);
            check(WhipEconomy.mayBuild(level,otherPos,other), "different hive unaffected");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(pending.tx()).state() == HiveSpendJournal.State.HELD && disk.hasPendingSpend(hive,HiveSpendJournal.Action.BUILD_WHIP), "pending persisted");
            UUID reduce = UUID.randomUUID(); check(data.tryReserve(otherHive,reduce,101,TreasuryLedger.Priority.GROWTH) && data.commit(reduce), "reduce balance");
            check(!WhipEconomy.mayBuild(level,otherPos,other) && WhipEconomy.begin(level,otherPos,other) == null, "insufficient funds");
            check(data.credit(otherHive,101), "restore funds");
            byte[] previous = Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat"));
            NbtIo.failWrites = true;
            try { check(WhipEconomy.begin(level,otherPos,other) == null, "failed prepare prevents action"); } finally { NbtIo.failWrites = false; }
            check(data.isWriteFailed() && java.util.Arrays.equals(previous, Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat")))
                    && level.getBlockState(otherPos.offset(0,1,0)).isAir(), "quarantine and unchanged world");
            var root2 = root.resolve("settle"); Files.createDirectories(root2); var l2 = new ServerLevel(new MinecraftServer(root2),"overworld");
            Mob b2 = new Mob(); UUID seed3=UUID.randomUUID(); check(HiveFocusGame.infect(l2,seed3,b2,new BlockPos(0,64,0)), "second world");
            var d2 = HiveEconomyStore.attachExisting(l2); UUID h2 = d2.starter(seed3).plan().hive(); var p2 = new BlockPos(5,64,0); site(l2,p2);
            var t2 = WhipEconomy.begin(l2,p2,b2); check(t2 != null && WhipEconomy.start(l2,p2,b2,t2), "second action");
            placePaid(l2,p2,b2,t2); check(WhipEconomy.bindBuilt(l2,p2,b2,t2), "second bind"); NbtIo.failWrites = true;
            try { WhipEconomy.finish(l2,p2,b2,t2); throw new AssertionError("finish failure hidden"); }
            catch (IllegalStateException expected) { } finally { NbtIo.failWrites = false; }
            var disk2 = HiveEconomyData.openExisting(root2.resolve("data/carnis_hive_economy_v6.dat"));
            check(d2.isWriteFailed() && disk2.spend(t2.tx()).state() == HiveSpendJournal.State.HELD && disk2.held(h2) == 50
                    && l2.getBlockState(p2.offset(0,1,0)).is(ModBlocks.THORN_WHIP.get()), "settle failure retains durable hold");
            System.out.println("WhipEconomyTest: PASS (fake NBT, stubbed world and supplied callback outcomes)");
        } finally {
            NbtIo.failWrites = false;
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
