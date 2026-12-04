import com.carnis.mod.economy.*;
import net.minecraft.core.BlockPos;
import java.util.UUID;
public final class SpendSchedulingTest {
    static void check(boolean v,String s) { if (!v) throw new AssertionError(s); }
    public static void main(String[] args) {
        var data=HiveEconomyData.emptyImage(); UUID hive=UUID.randomUUID(), other=UUID.randomUUID(), id=UUID.randomUUID();
        data.createHive(hive,100); data.credit(hive,219); data.createHive(other,0); data.credit(other,500);
        var center=new BlockPos(-35,64,-41); var action=HiveSpendJournal.Action.UPGRADE_ORGAN;
        check(!data.mayPrepareSpend(null,action,center.asLong(),id) && !data.mayPrepareSpend(UUID.randomUUID(),action,center.asLong(),id), "missing hive denied");
        check(!data.mayPrepareSpend(hive,action,center.asLong(),id), "one below reserve boundary");
        check(data.mayPrepareSpend(hive,HiveSpendJournal.Action.SENTINEL,center.asLong(),id), "emergency may use reserve");
        check(data.credit(hive,1) && data.mayPrepareSpend(hive,action,center.asLong(),id), "exact reserve boundary allowed");
        check(data.available(hive)==220 && data.held(hive)==0 && data.spendEntries().isEmpty(), "hint does not reserve or journal");
        var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),other,HiveSpendJournal.Action.INFECT_BLOCK,center.offset(1,0,1).asLong(),UUID.randomUUID());
        check(data.beginSpend(claim)==HiveSpendJournal.Result.APPLIED, "rival claim");
        check(!data.mayPrepareSpend(hive,HiveSpendJournal.Action.UPGRADE_DOME,center.asLong(),id), "cross-hive shell conflict");
        check(data.mayPrepareSpend(hive,action,center.asLong(),id), "nonoverlapping footprint allowed");
        check(data.settleSpend(claim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED, "release claim");
        check(data.mayPrepareSpend(hive,HiveSpendJournal.Action.UPGRADE_DOME,center.asLong(),id), "shell clear again");
        for (var face : net.minecraft.core.Direction.values()) {
            var vein = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),other,HiveSpendJournal.veinAction(face),center.asLong(),UUID.randomUUID());
            check(HiveSpendJournal.veinFace(vein.action()) == face && HiveSpendJournal.positions(vein).length == 2, "direction persisted");
            check(data.beginSpend(vein)==HiveSpendJournal.Result.APPLIED && data.claimsSpendPosition(center.asLong())
                    && data.claimsSpendPosition(center.relative(face).asLong()) && data.claimsVeinPosition(center.asLong()), "both vein cells claimed");
            check(data.settleSpend(vein.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED
                    && !data.claimsSpendPosition(center.asLong()) && !data.claimsSpendPosition(center.relative(face).asLong())
                    && !data.claimsVeinPosition(center.asLong()), "all claims released");
        }
        for (var face : net.minecraft.core.Direction.values()) {
            var source = center.offset(5,0,0); UUID tx = UUID.randomUUID(), sourceId = UUID.randomUUID();
            var plan = HiveSpendJournal.Plan.veinWithSource(tx,other,face,center.asLong(),source.asLong(),sourceId);
            check(HiveSpendJournal.sourceAwareVein(plan.action()) && HiveSpendJournal.veinFace(plan.action())==face
                    && HiveSpendJournal.positions(plan).length==3 && data.mayPrepareSpend(plan), "source-aware hint and geometry");
            var rival = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,source.asLong(),UUID.randomUUID());
            check(data.beginSpend(plan)==HiveSpendJournal.Result.APPLIED && data.claimsSpendPosition(source.asLong())
                    && !data.mayPrepareSpend(rival) && data.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT, "source blocks cross-hive spend");
            check(data.settleSpend(tx,HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED
                    && !data.claimsSpendPosition(source.asLong()), "source claim released");
            try { HiveSpendJournal.Plan.veinWithSource(UUID.randomUUID(),other,face,center.asLong(),center.asLong(),sourceId); throw new AssertionError("source/target overlap accepted"); }
            catch (IllegalArgumentException expected) { }
            try { HiveSpendJournal.Plan.veinWithSource(UUID.randomUUID(),other,face,center.asLong(),center.relative(face).asLong(),sourceId); throw new AssertionError("source/support overlap accepted"); }
            catch (IllegalArgumentException expected) { }
        }
        for (var face : net.minecraft.core.Direction.values()) {
            UUID tx=UUID.randomUUID();
            var absorption=HiveSpendJournal.Plan.initialPriceAt(tx,other,HiveSpendJournal.absorbAction(face),center.asLong(),UUID.randomUUID());
            check(HiveSpendJournal.absorbFace(absorption.action())==face && HiveSpendJournal.positions(absorption).length==2, "absorption face stored");
            check(data.beginSpend(absorption)==HiveSpendJournal.Result.APPLIED && data.hasPendingAbsorption(other)
                    && data.claimsSpendPosition(center.relative(face).asLong()) && !data.claimsSpendPositionExcept(center.asLong(),tx)
                    && data.claimsSpendPositionExcept(center.asLong(),UUID.randomUUID()), "absorption claim and own-claim exclusion");
            check(data.settleSpend(tx,HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED
                    && !data.hasPendingAbsorption(other) && !data.claimsSpendPosition(center.relative(face).asLong()), "absorption claims released");
        }
        for (var face : net.minecraft.core.Direction.values()) {
            UUID tx=UUID.randomUUID();
            var reinfection=HiveSpendJournal.Plan.initialPriceAt(tx,other,HiveSpendJournal.reinfectAction(face),center.asLong(),UUID.randomUUID());
            check(HiveSpendJournal.reinfectFace(reinfection.action())==face && HiveSpendJournal.positions(reinfection).length==2, "reinfection face stored");
            check(data.beginSpend(reinfection)==HiveSpendJournal.Result.APPLIED && data.hasPendingReinfection(other)
                    && data.claimsSpendPosition(center.asLong()) && data.claimsSpendPosition(center.relative(face).asLong())
                    && !data.claimsSpendPositionExcept(center.asLong(),tx), "reinfection both cells claimed");
            check(data.settleSpend(tx,HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED
                    && !data.hasPendingReinfection(other) && !data.claimsSpendPosition(center.relative(face).asLong()), "reinfection claims released");
        }
        var ri1=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),other,HiveSpendJournal.Action.REINFECT_UP,center.asLong(),UUID.randomUUID());
        var ri2=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),other,HiveSpendJournal.Action.REINFECT_DOWN,center.offset(4,0,0).asLong(),UUID.randomUUID());
        check(data.beginSpend(ri1)==HiveSpendJournal.Result.APPLIED && data.beginSpend(ri2)==HiveSpendJournal.Result.APPLIED, "two reinfection holds");
        check(data.settleSpend(ri1.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED && data.hasPendingReinfection(other),"one reinfection hold remains");
        check(data.settleSpend(ri2.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED && !data.hasPendingReinfection(other),"reinfection count clears");
        var one=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),other,HiveSpendJournal.veinAction(net.minecraft.core.Direction.UP),center.asLong(),UUID.randomUUID());
        var two=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),other,HiveSpendJournal.veinAction(net.minecraft.core.Direction.UP),center.offset(4,0,0).asLong(),UUID.randomUUID());
        check(data.beginSpend(one)==HiveSpendJournal.Result.APPLIED && data.beginSpend(two)==HiveSpendJournal.Result.APPLIED && data.hasPendingVeinGrowth(other), "counts distinct held veins");
        check(data.settleSpend(one.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED && data.hasPendingVeinGrowth(other),"one remaining keeps pending gate");
        check(data.settleSpend(two.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED && !data.hasPendingVeinGrowth(other),"last settlement clears pending gate");
        System.out.println("SpendSchedulingTest: PASS (read-only model hint; no game AI)");
    }
}
