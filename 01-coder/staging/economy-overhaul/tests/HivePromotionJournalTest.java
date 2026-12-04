import com.carnis.mod.economy.HiveEconomyData;
import com.carnis.mod.economy.HiveOwnership;
import com.carnis.mod.economy.HivePromotionJournal;
import com.carnis.mod.economy.HivePromotionJournal.Evidence;
import com.carnis.mod.economy.HivePromotionJournal.Result;
import com.carnis.mod.economy.TreasuryLedger;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;

public final class HivePromotionJournalTest {
    static void check(boolean v, String msg) { if (!v) throw new AssertionError(msg); }
    static HivePromotionJournal.Plan plan(UUID hive, long parent, UUID parentId, long first, long second) {
        return new HivePromotionJournal.Plan(UUID.randomUUID(), hive, parent, parentId,
                first, UUID.randomUUID(), second, UUID.randomUUID(), UUID.randomUUID(), 200);
    }
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("carnis-promotion-test-");
        try {
            Path file = dir.resolve("economy.dat"); UUID hive = UUID.randomUUID(), parent = UUID.randomUUID();
            HiveEconomyData image = HiveEconomyData.emptyImage();
            image.createHive(hive, 100); image.credit(hive, 500);
            check(image.bindBlock(1, parent, hive, HiveOwnership.BlockKind.HEART), "parent bound");
            var p = plan(hive, 1, parent, 2, 3);
            UUID otherHive = UUID.randomUUID(); image.createHive(otherHive, 0); image.credit(otherHive, 200);
            var competing = com.carnis.mod.economy.HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), otherHive,
                    com.carnis.mod.economy.HiveSpendJournal.Action.SMALL_ORGAN, 2, UUID.randomUUID());
            check(image.beginSpend(competing) == com.carnis.mod.economy.HiveSpendJournal.Result.APPLIED, "other hive reserves location");
            check(image.beginPromotion(p) == Result.CONFLICT, "promotion does not overlap pending spend");
            check(image.settleSpend(competing.transaction(), com.carnis.mod.economy.HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)
                    == com.carnis.mod.economy.HiveSpendJournal.Result.APPLIED, "release competing location");
            UUID priorHold = UUID.randomUUID();
            check(image.tryReserve(hive, priorHold, 1, TreasuryLedger.Priority.EMERGENCY), "prior hold");
            check(image.beginPromotion(p) == Result.CONFLICT, "unresolved earlier hold blocks promotion");
            check(image.refund(priorHold), "resolve earlier hold");
            var underpriced = new HivePromotionJournal.Plan(UUID.randomUUID(), hive, 1, parent, 2, UUID.randomUUID(), 3, UUID.randomUUID(), UUID.randomUUID(), 1);
            check(image.beginPromotion(underpriced) == Result.CONFLICT && image.available(hive) == 500, "reject invented price");
            check(image.beginPromotion(p) == Result.APPLIED, "begin");
            check(image.available(hive) == 300 && image.held(hive) == 200, "funds reserved");
            check(image.hasPendingPromotion(hive), "hive frozen while pending");
            var overlap = com.carnis.mod.economy.HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), otherHive,
                    com.carnis.mod.economy.HiveSpendJournal.Action.SMALL_ORGAN, 3, UUID.randomUUID());
            check(image.beginSpend(overlap) == com.carnis.mod.economy.HiveSpendJournal.Result.CONFLICT, "other hive cannot spend on pending promotion location");
            check(!image.mayPrepareSpend(hive, com.carnis.mod.economy.HiveSpendJournal.Action.BUILD_WHIP, 999, UUID.randomUUID()), "pending promotion prevents scheduling");
            check(!image.mayPrepareSpend(otherHive, com.carnis.mod.economy.HiveSpendJournal.Action.BUILD_BASIN_SMALL, 3, UUID.randomUUID()), "promotion position prevents competing footprint");
            check(!image.credit(hive, 1) && !image.tryReserve(hive, UUID.randomUUID(), 1, TreasuryLedger.Priority.EMERGENCY), "pending hive cannot credit or spend");
            check(!image.bindBlock(99, UUID.randomUUID(), hive, HiveOwnership.BlockKind.HEART), "pending hive cannot add nodes");
            check(image.beginPromotion(p) == Result.ALREADY_APPLIED, "begin retry");
            check(!image.commit(p.tx()) && !image.refund(p.tx()), "generic settlement blocked");
            check(!image.removeBlock(1, parent) && !image.bindBlock(2, UUID.randomUUID(), hive, HiveOwnership.BlockKind.HEART), "reserved positions protected");
            check(!image.bindEntity(p.nexus(), hive, HiveOwnership.EntityKind.NEXUS), "reserved entity protected");
            check(image.beginPromotion(plan(hive, 1, parent, 4, 5)) == Result.CONFLICT, "concurrent parent");
            check(image.finishPromotion(p.tx(), Evidence.UNKNOWN) == Result.DEFER, "unknown world defers commit");
            check(image.abortPromotion(p.tx(), Evidence.UNKNOWN) == Result.DEFER, "unknown world defers refund");
            HiveEconomyData prepared = HiveEconomyData.bootstrapNew(file, image);
            check(prepared.held(hive) == 200 && prepared.promotion(p.tx()).state() == HivePromotionJournal.State.PREPARED, "prepared persisted");
            check(prepared.hasPendingPromotion(hive) && !prepared.credit(hive, 1), "pending freeze restored from disk");
            check(prepared.finishPromotion(p.tx(), Evidence.ORIGINAL_ONLY) == Result.DEFER, "wrong evidence");
            check(prepared.finishPromotion(p.tx(), Evidence.TRANSFORMED) == Result.APPLIED, "commit on supplied evidence");
            check(prepared.available(hive) == 300 && prepared.held(hive) == 0 && !prepared.hasPendingPromotion(hive), "cost once, unfreeze");
            check(prepared.block(1) == null && prepared.block(2).instance().equals(p.firstInstance())
                    && prepared.block(3).instance().equals(p.secondInstance()) && prepared.entity(p.nexus()).hive().equals(hive), "registry promoted");
            check(prepared.finishPromotion(p.tx(), Evidence.TRANSFORMED) == Result.ALREADY_APPLIED, "commit retry");
            check(prepared.abortPromotion(p.tx(), Evidence.ORIGINAL_ONLY) == Result.CONFLICT, "cannot refund committed");
            check(!prepared.tryReserve(hive, p.tx(), 1, TreasuryLedger.Priority.EMERGENCY), "tx id not reused");
            prepared.save(file.toFile());
            HiveEconomyData restored = HiveEconomyData.openExisting(file);
            check(restored.promotion(p.tx()).state() == HivePromotionJournal.State.COMMITTED && restored.available(hive) == 300, "committed persisted");
            check(restored.finishPromotion(p.tx(), Evidence.TRANSFORMED) == Result.ALREADY_APPLIED, "replay after restart");
            UUID parent2 = UUID.randomUUID(); check(restored.bindBlock(10, parent2, hive, HiveOwnership.BlockKind.HEART), "second heart");
            var q = plan(hive, 10, parent2, 11, 12);
            check(restored.beginPromotion(q) == Result.APPLIED && restored.available(hive) == 100, "second hold");
            check(restored.abortPromotion(q.tx(), Evidence.TRANSFORMED) == Result.DEFER, "cannot abort transformed");
            check(restored.abortPromotion(q.tx(), Evidence.ORIGINAL_ONLY) == Result.APPLIED && restored.available(hive) == 300, "abort refund once");
            check(restored.abortPromotion(q.tx(), Evidence.ORIGINAL_ONLY) == Result.ALREADY_APPLIED && restored.available(hive) == 300, "abort replay");
            check(restored.block(10).instance().equals(parent2), "parent retained");
            UUID poor = UUID.randomUUID(), poorParent = UUID.randomUUID();
            restored.createHive(poor, 100); restored.credit(poor, 250); restored.bindBlock(20, poorParent, poor, HiveOwnership.BlockKind.HEART);
            check(restored.beginPromotion(plan(poor, 20, poorParent, 21, 22)) == Result.NO_FUNDS, "reserve respected");
            check(restored.available(poor) == 250 && restored.held(poor) == 0, "failed begin no charge");
            // An inconsistent journal/hold snapshot must be rejected on load.
            HiveEconomyData corrupted = HiveEconomyData.emptyImage(); UUID x = UUID.randomUUID(), px = UUID.randomUUID();
            corrupted.createHive(x, 0); corrupted.credit(x, 300); corrupted.bindBlock(100, px, x, HiveOwnership.BlockKind.HEART);
            corrupted.beginPromotion(plan(x, 100, px, 101, 102));
            CompoundTag payload = corrupted.save(new CompoundTag());
            payload.getCompound("Treasury").getList("Holds", 10).getCompound(0).putLong("Amount", 199);
            CompoundTag disk = new CompoundTag(); disk.put("data", payload); Path invalid = dir.resolve("invalid.dat");
            NbtIo.writeCompressed(disk, invalid.toFile());
            try { HiveEconomyData.openExisting(invalid); throw new AssertionError("invalid hold accepted"); }
            catch (IOException expected) { }
            System.out.println("HivePromotionJournalTest: PASS (supplied evidence, fake NBT, real filesystem)");
        } finally {
            try (var paths = Files.walk(dir)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (IOException e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
