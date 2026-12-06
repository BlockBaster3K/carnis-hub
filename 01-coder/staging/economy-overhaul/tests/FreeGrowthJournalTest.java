import com.carnis.mod.economy.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import java.nio.file.Files;
import java.util.List;
import java.util.UUID;

public final class FreeGrowthJournalTest {
    static void check(boolean b, String m) { if (!b) throw new AssertionError(m); }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("free-growth-journal-");
        try {
            UUID hive = UUID.randomUUID(), heart = UUID.randomUUID();
            var image = HiveEconomyData.emptyImage();
            image.createHive(hive, 100); image.credit(hive, 500);
            check(image.bindBlock(1, heart, hive, HiveOwnership.BlockKind.HEART), "heart");
            var file = root.resolve("data.dat"); var data = HiveEconomyData.bootstrapNew(file, image);
            var promotion = new HivePromotionJournal.Plan(UUID.randomUUID(), hive, 1, heart, 2, UUID.randomUUID(),
                    3, UUID.randomUUID(), UUID.randomUUID(), 200);
            var target = new BlockPos(100, 64, 100); var source = target.offset(3, 0, 0);
            var plan = HiveSpendJournal.Plan.veinWithSource(UUID.randomUUID(), hive, Direction.NORTH,
                    target.asLong(), source.asLong(), UUID.randomUUID());
            check(plan.cost() == 0 && data.mayPrepareSpend(plan), "new vein is free");
            check(data.prepareSpendDurably(plan) == HiveSpendJournal.Result.APPLIED && data.available(hive) == 500 && data.held(hive) == 0,
                    "free journal claim, no monetary hold");
            check(data.beginPromotion(promotion) == HivePromotionJournal.Result.CONFLICT, "unsettled free operation blocks promotion");
            check(!data.tryReserve(hive, plan.transaction(), 1, TreasuryLedger.Priority.EMERGENCY), "free tx cannot be reused as monetary hold");
            var reloaded = HiveEconomyData.openExisting(file);
            check(reloaded.hasPendingVeinGrowth(hive) && reloaded.claimsSpendPosition(source.asLong())
                    && reloaded.beginPromotion(promotion) == HivePromotionJournal.Result.CONFLICT, "free claim and promotion fence survive restart");
            check(reloaded.settleSpend(plan.transaction(), HiveSpendJournal.Evidence.UNKNOWN) == HiveSpendJournal.Result.DEFER, "unknown remains held");
            check(reloaded.settleSpend(plan.transaction(), HiveSpendJournal.Evidence.SUCCEEDED) == HiveSpendJournal.Result.APPLIED
                    && reloaded.settleSpend(plan.transaction(), HiveSpendJournal.Evidence.SUCCEEDED) == HiveSpendJournal.Result.ALREADY_APPLIED,
                    "free commit idempotent");
            check(reloaded.beginPromotion(promotion) == HivePromotionJournal.Result.APPLIED, "settlement unblocks promotion");
            check(reloaded.abortPromotion(promotion.tx(), HivePromotionJournal.Evidence.ORIGINAL_ONLY) == HivePromotionJournal.Result.APPLIED, "abort promotion");
            UUID budget = UUID.randomUUID();
            check(reloaded.tryReserve(hive, budget, 500, TreasuryLedger.Priority.EMERGENCY), "all funds held");
            var absorb = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), hive, HiveSpendJournal.Action.ABSORB_NORTH,
                    target.offset(10, 0, 0).asLong(), UUID.randomUUID());
            check(absorb.cost() == 0 && reloaded.mayPrepareSpend(absorb)
                    && reloaded.beginSpend(absorb) == HiveSpendJournal.Result.APPLIED && reloaded.available(hive) == 0,
                    "free buffer below reserve and zero balance");
            check(reloaded.settleSpend(absorb.transaction(), HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT) == HiveSpendJournal.Result.APPLIED
                    && reloaded.held(hive) == 500 && reloaded.refund(budget), "free cancellation does not change unrelated hold");
            boolean rejected = false;
            try { new HiveSpendJournal.Plan(UUID.randomUUID(), hive, HiveSpendJournal.Action.REINFECT_UP, 0,
                    target.asLong(), UUID.randomUUID()); } catch (IllegalArgumentException expected) { rejected = true; }
            check(rejected, "paid reinfection cannot be forged free");
            var ledger = new TreasuryLedger(); ledger.create(hive, 500, 0);
            UUID oldTx = UUID.randomUUID();
            var old = new HiveSpendJournal.Plan(oldTx, hive, HiveSpendJournal.Action.GROW_VEIN_SOURCE_NORTH, 5,
                    target.asLong(), oldTx, source.asLong(), UUID.randomUUID());
            check(ledger.tryReserve(hive, oldTx, 5, TreasuryLedger.Priority.GROWTH), "legacy paid hold");
            var journal = HiveSpendJournal.restore(List.of(new HiveSpendJournal.Entry(old, HiveSpendJournal.State.HELD)), ledger);
            check(journal.settle(oldTx, HiveSpendJournal.Evidence.SUCCEEDED, ledger) == HiveSpendJournal.Result.APPLIED
                    && ledger.available(hive) == 495 && HiveSpendJournal.validGrowthReceipt(old.action(), old.cost()), "legacy paid vein recovers and charges exactly once");
            UUID oldBufferTx = UUID.randomUUID();
            var oldBuffer = new HiveSpendJournal.Plan(oldBufferTx, hive, HiveSpendJournal.Action.ABSORB_NORTH, 5,
                    target.offset(10,0,0).asLong(), UUID.randomUUID());
            check(ledger.tryReserve(hive, oldBufferTx, 5, TreasuryLedger.Priority.GROWTH), "legacy buffer hold");
            var recovered = HiveSpendJournal.restore(List.of(new HiveSpendJournal.Entry(oldBuffer, HiveSpendJournal.State.HELD)), ledger);
            check(recovered.settle(oldBufferTx, HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT, ledger) == HiveSpendJournal.Result.APPLIED
                    && ledger.available(hive) == 495 && HiveSpendJournal.validGrowthReceipt(oldBuffer.action(), oldBuffer.cost()), "legacy buffer refunds exactly once");
            System.out.println("FreeGrowthJournalTest: PASS (real journal and disk, fake NBT; no Forge world)");
        } finally {
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
