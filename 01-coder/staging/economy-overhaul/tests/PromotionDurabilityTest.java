import com.carnis.mod.economy.HiveEconomyData;
import com.carnis.mod.economy.HiveOwnership;
import com.carnis.mod.economy.HivePromotionJournal;
import com.carnis.mod.economy.HivePromotionJournal.Result;
import net.minecraft.nbt.NbtIo;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;

public final class PromotionDurabilityTest {
    static void check(boolean v, String s) { if (!v) throw new AssertionError(s); }
    static void rejected(Runnable r) { try { r.run(); throw new AssertionError("expected refusal"); } catch (IllegalStateException expected) { } }
    static HivePromotionJournal.Plan plan(UUID hive, UUID parent) {
        return new HivePromotionJournal.Plan(UUID.randomUUID(), hive, 1, parent, 2, UUID.randomUUID(), 3, UUID.randomUUID(), UUID.randomUUID(), 200);
    }
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("carnis-durable-promotion-");
        try {
            UUID hive = UUID.randomUUID(), parent = UUID.randomUUID();
            HiveEconomyData image = HiveEconomyData.emptyImage(); image.createHive(hive, 100); image.credit(hive, 500);
            image.bindBlock(1, parent, hive, HiveOwnership.BlockKind.HEART);
            var p = plan(hive, parent);
            rejected(() -> image.preparePromotionDurably(p));
            check(image.promotion(p.tx()) == null && image.available(hive) == 500, "unbound refuses before reservation");
            Path file = dir.resolve("economy.dat"); HiveEconomyData live = HiveEconomyData.bootstrapNew(file, image);
            check(live.beginPromotion(p) == Result.APPLIED, "normal prepare is memory only");
            check(HiveEconomyData.openExisting(file).promotion(p.tx()) == null, "ordinary prepare not durable");
            // Even an erroneous external dirty reset cannot make a retry acknowledge an unsaved journal.
            live.setDirty(false);
            check(live.preparePromotionDurably(p) == Result.ALREADY_APPLIED, "durable retry");
            HiveEconomyData disk = HiveEconomyData.openExisting(file);
            check(disk.promotion(p.tx()).state() == HivePromotionJournal.State.PREPARED && disk.held(hive) == 200, "hold and journal on disk");
            check(live.preparePromotionDurably(p) == Result.ALREADY_APPLIED, "idempotent durable retry");
            check(live.finishPromotion(p.tx(), HivePromotionJournal.Evidence.TRANSFORMED) == Result.APPLIED, "test evidence");
            // This commit is deliberately not acknowledged as world-durable.
            check(HiveEconomyData.openExisting(file).promotion(p.tx()).state() == HivePromotionJournal.State.PREPARED, "finish is not yet durable");
            live.save(file.toFile());
            check(HiveEconomyData.openExisting(file).promotion(p.tx()).state() == HivePromotionJournal.State.COMMITTED, "finished snapshot saved");
            UUID hive2 = UUID.randomUUID(), parent2 = UUID.randomUUID();
            HiveEconomyData next = HiveEconomyData.emptyImage(); next.createHive(hive2, 0); next.credit(hive2, 400);
            next.bindBlock(1, parent2, hive2, HiveOwnership.BlockKind.HEART);
            Path failFile = dir.resolve("fail.dat"); HiveEconomyData writer = HiveEconomyData.bootstrapNew(failFile, next);
            byte[] original = Files.readAllBytes(failFile); var q = plan(hive2, parent2);
            NbtIo.failWrites = true;
            try { rejected(() -> writer.preparePromotionDurably(q)); } finally { NbtIo.failWrites = false; }
            check(writer.isWriteFailed() && writer.isDirty(), "failed writer quarantined");
            check(java.util.Arrays.equals(original, Files.readAllBytes(failFile)), "injected pre-rename failure kept original");
            rejected(() -> writer.preparePromotionDurably(q));
            rejected(() -> writer.credit(hive2, 1));
            rejected(() -> writer.abortPromotion(q.tx(), HivePromotionJournal.Evidence.ORIGINAL_ONLY));
            rejected(() -> writer.save(failFile.toFile()));
            HiveEconomyData knownDisk = HiveEconomyData.openExisting(failFile);
            check(knownDisk.promotion(q.tx()) == null && knownDisk.available(hive2) == 400, "independent read after known failure");
            System.out.println("PromotionDurabilityTest: PASS (fake NBT, pre-rename injected failure, local filesystem)");
        } finally {
            try (var paths = Files.walk(dir)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (IOException e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
