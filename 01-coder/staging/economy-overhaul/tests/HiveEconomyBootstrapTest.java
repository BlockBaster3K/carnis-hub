import com.carnis.mod.economy.HiveEconomyData;
import com.carnis.mod.economy.LegacyFundEscrow;
import com.carnis.mod.economy.PreyYieldPolicy;
import net.minecraft.nbt.NbtIo;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.FileAlreadyExistsException;
import java.util.Arrays;
import java.util.UUID;
public final class HiveEconomyBootstrapTest {
    static void check(boolean v, String msg) { if (!v) throw new AssertionError(msg); }
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("carnis-bootstrap-test-");
        try {
            Path file = dir.resolve("economy.dat");
            HiveEconomyData image = HiveEconomyData.emptyImage(); UUID hive = UUID.randomUUID();
            image.createHive(hive, 100);
            check(image.captureLegacyFund("global-dimension", 500) == LegacyFundEscrow.CaptureResult.CAPTURED, "captured seed");
            NbtIo.failWrites = true;
            try { HiveEconomyData.bootstrapNew(file, image); throw new AssertionError("write failure accepted"); }
            catch (IOException expected) { }
            finally { NbtIo.failWrites = false; }
            check(!Files.exists(file), "failure does not publish");
            try (var listing = Files.list(dir)) { check(listing.count() == 0, "temp cleaned"); }
            HiveEconomyData bound = HiveEconomyData.bootstrapNew(file, image);
            check(bound.hasHive(hive) && bound.migrationSnapshot().remaining() == 500, "seed preserved");
            check(image.isBootstrapConsumed(), "published seed consumed");
            try { image.credit(hive, 1); throw new AssertionError("published seed reused"); }
            catch (IllegalStateException expected) { }
            try { HiveEconomyData.bootstrapNew(dir.resolve("duplicate.dat"), image); throw new AssertionError("duplicate bootstrap"); }
            catch (IllegalStateException expected) { }
            check(!Files.exists(dir.resolve("duplicate.dat")), "no duplicate image");
            byte[] before = Files.readAllBytes(file);
            HiveEconomyData conflicting = HiveEconomyData.emptyImage();
            try { HiveEconomyData.bootstrapNew(file, conflicting); throw new AssertionError("overwrote"); }
            catch (FileAlreadyExistsException expected) { }
            check(conflicting.isBootstrapConsumed(), "publication attempt consumes seed even on conflict");
            try { HiveEconomyData.bootstrapNew(dir.resolve("conflict-copy.dat"), conflicting); throw new AssertionError("ambiguous seed reused"); }
            catch (IllegalStateException expected) { }
            check(Arrays.equals(before, Files.readAllBytes(file)), "existing file unchanged");
            check(bound.allocateLegacyFund("assignment", hive, 200) == LegacyFundEscrow.AllocationResult.APPLIED, "allocate");
            UUID cow = UUID.randomUUID();
            check(bound.awardPreyKill(cow, hive, PreyYieldPolicy.Size.NORMAL), "prey kill");
            check(bound.consumePrey(cow, hive, PreyYieldPolicy.Size.NORMAL, PreyYieldPolicy.Method.POOL), "prey consumed");
            bound.save(file.toFile());
            HiveEconomyData again = HiveEconomyData.openExisting(file);
            check(again.available(hive) == 230 && again.migrationSnapshot().remaining() == 300, "reopened allocation");
            check(again.allocateLegacyFund("assignment", hive, 200) == LegacyFundEscrow.AllocationResult.ALREADY_APPLIED, "idempotence");
            check(!again.consumePrey(cow, hive, PreyYieldPolicy.Size.NORMAL, PreyYieldPolicy.Method.MAW)
                    && again.available(hive) == 230, "prey replay after restart");
            System.out.println("HiveEconomyBootstrapTest: PASS (fake NBT, real filesystem)");
        } finally {
            try (var paths = Files.walk(dir)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (IOException e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
