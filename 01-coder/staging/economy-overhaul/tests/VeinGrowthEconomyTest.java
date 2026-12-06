import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.*;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.world.infection.VeinTierEngine;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicInteger;
public final class VeinGrowthEconomyTest {
    static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
    static BlockState vein(){var s=ModBlocks.FLESH_VEINS.get().defaultBlockState(); s.testFace=Direction.NORTH; return s;}
    static BlockState soil(ServerLevel l,BlockPos p){var s=new BlockState();s.type=new Object();s.solid=true;l.testStates.put(p,s);return s;}
    public static void main(String[] args) throws Exception {
        var root=Files.createTempDirectory("vein-growth-");
        try {
            var l=new ServerLevel(new MinecraftServer(root),"overworld"); var member=new Mob(); var starter=UUID.randomUUID();
            check(HiveFocusGame.infect(l,starter,member,new BlockPos(0,64,0)),"focus");
            var data=HiveEconomyStore.attachExisting(l); UUID hive=data.starter(starter).plan().hive();
            var tissue=new BlockPos(2,64,0); check(SeedFleshEconomy.seed(l,member,tissue,soil(l,tissue)),"paid tissue");
            var target=new BlockPos(3,64,0); soil(l,target.relative(Direction.NORTH)); var state=vein();
            check(!VeinGrowthEconomy.grow(l,tissue,target,Direction.SOUTH,state,()->true) && data.available(hive)==145,"missing placement face refused");
            var reads=new AtomicInteger();
            check(!VeinGrowthEconomy.grow(l,tissue,target,Direction.NORTH,state,()->reads.incrementAndGet()==1)
                    && data.available(hive)==145 && data.held(hive)==0 && l.testSetCalls==1,"revalidation before start refunds without mutation");
            UUID noFunds = UUID.randomUUID();
            check(data.tryReserve(hive, noFunds, 145, TreasuryLedger.Priority.EMERGENCY), "reserve all funds");
            l.testSetHook=()->{
                check(!VeinGrowthEconomy.legacyVeinAllowed(l,target),"claim guards callback before NBT binding");
                check(data.claimsSpendPosition(target.asLong()) && data.claimsSpendPosition(target.relative(Direction.NORTH).asLong())
                        && data.claimsSpendPosition(tissue.asLong()), "target, support and source claimed during callbacks");
                check(!DestructionFence.allowed(l,tissue) && SeedFleshEconomy.owner(l,tissue)==null
                        && !com.carnis.mod.block.FleshIncineration.tryBurn(l,tissue,l.getBlockState(tissue)), "source frozen for reentrant destroy and unrelated operations");
                var own=data.spendEntries().stream().filter(e -> e.state()==HiveSpendJournal.State.HELD && HiveSpendJournal.sourceAwareVein(e.plan().action())).findFirst().orElseThrow().plan();
                check(SeedFleshEconomy.ownerForSpend(l,tissue,own.transaction()).equals(hive), "only own operation can revalidate source");
                check(own.sourcePosition()==tissue.asLong() && own.sourceInstance().equals(((FleshTransitionBlockEntity)l.getBlockEntity(tissue)).economicInstanceId()), "source identity saved");
                try {
                    var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
                    check(disk.claimsSpendPosition(tissue.asLong()) && disk.spend(own.transaction()).plan().equals(own), "source hold durable before callback");
                } catch (java.io.IOException ex) { throw new AssertionError(ex); }
                var rival=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,target.relative(Direction.NORTH).asLong(),UUID.randomUUID());
                check(data.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT,"support cannot be claimed concurrently");
            };
            check(VeinGrowthEconomy.grow(l,tissue,target,Direction.NORTH,state,()->true) && data.available(hive)==0,"root grown at zero funds"); l.testSetHook=null;
            check(data.refund(noFunds), "restore funds");
            var be=(FleshVeinsBlockEntity)l.getBlockEntity(target); UUID tx=be.economicInstanceId();
            check(hive.equals(VeinGrowthEconomy.owner(l,target)) && data.available(hive)==145 && VeinTierEngine.calls==1,"owner and price");
            check(!VeinGrowthEconomy.legacyVeinAllowed(l,target),"no legacy fallback");
            var domeSnapshot=DomeShellFence.capture(l,target,hive,null);
            check(domeSnapshot!=null && !DomeShellFence.legacyAllowed(l,target), "confirmed own vein allowed for paid dome, not unjournaled ring");
            check(DomeShellFence.capture(l,target,UUID.randomUUID(),null)==null, "confirmed foreign vein rejected");
            var domePlan=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.UPGRADE_DOME,target.offset(-1,0,-1).asLong(),UUID.randomUUID());
            check(data.beginSpend(domePlan)==HiveSpendJournal.Result.APPLIED, "dome claim for vein");
            check(DomeShellFence.same(l,domeSnapshot,hive,domePlan.transaction()) && DomeShellFence.capture(l,target,hive,null)==null,
                    "only own dome claim permits revalidation of confirmed vein");
            check(data.settleSpend(domePlan.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release dome test claim");
            var restored=new FleshVeinsBlockEntity(); restored.loadForTest(be.saveForTest()); l.testBlockEntities.put(target,restored);
            check(hive.equals(VeinGrowthEconomy.owner(l,target)),"NBT roundtrip");
            var copy=new BlockPos(4,64,0); soil(l,copy.relative(Direction.NORTH)); l.testStates.put(copy,vein()); var copied=new FleshVeinsBlockEntity(); copied.loadForTest(be.saveForTest()); l.testBlockEntities.put(copy,copied);
            check(VeinGrowthEconomy.owner(l,copy)==null && !VeinGrowthEconomy.legacyVeinAllowed(l,copy),"copied vein not authoritative and no fallback");
            var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,target.asLong(),UUID.randomUUID());
            check(data.prepareSpendDurably(claim)==HiveSpendJournal.Result.APPLIED && VeinGrowthEconomy.owner(l,target)==null,
                    "pending spatial claim freezes source");
            check(data.settleSpend(claim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release competing claim"); data.flushDurably();
            check(hive.equals(VeinGrowthEconomy.owner(l,target)),"source usable after claim released");
            var child=new BlockPos(3,64,1); soil(l,child.relative(Direction.UP));
            var childState=vein(); childState.testFace=Direction.UP;
            VeinTierEngine.hook=()->check(data.claimsSpendPosition(target.asLong()) && !DestructionFence.allowed(l,target),"parent source stays held during tier pulse");
            check(VeinGrowthEconomy.grow(l,target,child,Direction.UP,childState,()->true) && data.available(hive)==145 && hive.equals(VeinGrowthEconomy.owner(l,child)) && VeinTierEngine.calls==2,"owner propagated through verified parent"); VeinTierEngine.hook=null;
            var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(tx).state()==HiveSpendJournal.State.COMMITTED && disk.available(hive)==145,"journal durable");
            var blocked=new BlockPos(8,64,0); l.testStates.put(blocked,soil(l,blocked));
            int calls=l.testSetCalls; check(!VeinGrowthEconomy.grow(l,target,blocked,Direction.NORTH,vein(),()->true) && l.testSetCalls==calls,"only empty target allowed");
            var future=new BlockPos(5,64,0); soil(l,future.relative(Direction.NORTH));
            l.testSetHook=()->check(data.claimsSpendPosition(target.asLong()) && !DestructionFence.allowed(l,target),"source two blocks away protected by its own claim"); l.testSetThrowsAfter=true;
            check(!VeinGrowthEconomy.grow(l,target,future,Direction.NORTH,vein(),()->true),"exception reported"); l.testSetThrowsAfter=false;l.testSetHook=null;
            check(!DestructionFence.allowed(l,target),"uncertain operation continues fencing source");
            check(data.held(hive)==0 && data.claimsVeinPosition(future.asLong()) && !VeinGrowthEconomy.legacyVeinAllowed(l,future) && VeinGrowthEconomy.owner(l,future)==null,"unknown result held and cannot act as legacy");
            var held=data.spendEntries().stream().filter(e->HiveSpendJournal.veinFace(e.plan().action())!=null && e.state()==HiveSpendJournal.State.HELD).findFirst().orElseThrow();
            var reloaded=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(reloaded.claimsVeinPosition(future.asLong()) && reloaded.claimsSpendPosition(future.relative(Direction.NORTH).asLong())
                    && reloaded.claimsSpendPosition(target.asLong()) && held.plan().sourcePosition()==target.asLong()
                    && held.plan().sourceInstance().equals(restored.economicInstanceId())
                    && reloaded.hasPendingVeinGrowth(hive) && reloaded.spend(held.plan().transaction()).state()==HiveSpendJournal.State.HELD,"held claim survives reload");
            check(!VeinGrowthEconomy.grow(l,target,new BlockPos(6,64,0),Direction.NORTH,vein(),()->true),"pending hive action blocks retries");
            var other=new ServerLevel(new MinecraftServer(root),"other"); var otherMob=new Mob(); var otherSeed=UUID.randomUUID();
            check(HiveFocusGame.infect(other,otherSeed,otherMob,new BlockPos(0,64,0)),"separate test hive");
            var otherData=HiveEconomyStore.attachExisting(other); var otherHive=otherData.starter(otherSeed).plan().hive();
            var origin=new BlockPos(2,64,0); check(SeedFleshEconomy.seed(other,otherMob,origin,soil(other,origin)),"other tissue");
            var prior=(FleshTransitionBlockEntity)other.getBlockEntity(origin); var replacement=new FleshTransitionBlockEntity(); replacement.loadForTest(prior.saveForTest());
            var dest=new BlockPos(3,64,0); soil(other,dest.relative(Direction.NORTH));
            other.testSetHook=()->other.testBlockEntities.put(origin,replacement);
            check(!VeinGrowthEconomy.grow(other,origin,dest,Direction.NORTH,vein(),()->true) && otherData.held(otherHive)==0,
                    "source entity replaced inside callback leaves hold even with copied NBT");
            other.testSetHook=null;
            System.out.println("VeinGrowthEconomyTest: PASS (stubbed world, fake NBT and disk)");
        } finally { VeinTierEngine.hook=null; try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});} }
    }
}
