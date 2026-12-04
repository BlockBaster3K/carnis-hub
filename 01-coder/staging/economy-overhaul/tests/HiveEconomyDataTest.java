import com.carnis.mod.economy.HiveEconomyData;
import com.carnis.mod.economy.HiveOwnership;
import com.carnis.mod.economy.LegacyFundEscrow;
import com.carnis.mod.economy.TreasuryLedger;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;

public final class HiveEconomyDataTest {
    static void check(boolean v, String message) { if (!v) throw new AssertionError(message); }
    static void failOpen(Path p) throws Exception {
        try { HiveEconomyData.openExisting(p); throw new AssertionError("expected IOException"); }
        catch (IOException expected) { }
    }
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("carnis-test-");
        try {
            Path file = dir.resolve("economy.dat");
            failOpen(file); check(!Files.exists(file), "missing file not created");
            Files.writeString(file, "corrupted and must not be overwritten");
            failOpen(file); check(Files.readString(file).startsWith("corrupted"), "corrupt file untouched");
            HiveEconomyData seed = HiveEconomyData.emptyImage();
            UUID hive = UUID.randomUUID(), instance = UUID.randomUUID(), tx = UUID.randomUUID();
            check(seed.createHive(hive, 100), "create hive");
            check(seed.bindBlock(1, instance, hive, HiveOwnership.BlockKind.HEART), "bind heart");
            check(seed.importOnce("legacy:heart", hive, 160) == TreasuryLedger.ImportResult.APPLIED, "import");
            check(seed.captureLegacyFund("legacy:dimension", 1000) == LegacyFundEscrow.CaptureResult.CAPTURED, "capture global");
            check(seed.allocateLegacyFund("phase-a", hive, 100) == LegacyFundEscrow.AllocationResult.APPLIED, "escrow allocation");
            check(seed.tryReserve(hive, tx, 20, TreasuryLedger.Priority.GROWTH), "hold");
            CompoundTag disk = new CompoundTag(); disk.put("data", seed.save(new CompoundTag()));
            NbtIo.writeCompressed(disk, file.toFile());
            byte[] completeGzip = Files.readAllBytes(file);
            byte[] brokenCrc = completeGzip.clone(); brokenCrc[brokenCrc.length - 8] ^= 1;
            Path badCrc = dir.resolve("bad-crc.dat"); Files.write(badCrc, brokenCrc);
            failOpen(badCrc); check(java.util.Arrays.equals(brokenCrc, Files.readAllBytes(badCrc)), "bad gzip retained");
            Files.delete(badCrc);
            HiveEconomyData live = HiveEconomyData.openExisting(file);
            check(live.hasHive(hive) && live.block(1).instance().equals(instance), "ownership restored");
            check(live.available(hive) == 240 && live.held(hive) == 20, "balance restored");
            check(live.importOnce("legacy:heart", hive, 160) == TreasuryLedger.ImportResult.ALREADY_APPLIED, "import restored");
            check(live.migrationSnapshot().remaining() == 900, "escrow restored");
            check(live.allocateLegacyFund("phase-a", hive, 100) == LegacyFundEscrow.AllocationResult.ALREADY_APPLIED, "allocation idempotent");
            try { live.importOnce("migration-global/evil", hive, 1); throw new AssertionError("reserved key accepted"); }
            catch (IllegalArgumentException expected) { }
            check(live.refund(tx) && live.credit(hive, 5), "update");
            byte[] originalBytes = Files.readAllBytes(file);
            NbtIo.failWrites = true;
            try { live.save(file.toFile()); throw new AssertionError("failed write accepted"); }
            catch (IllegalStateException expected) { }
            finally { NbtIo.failWrites = false; }
            check(live.isDirty() && java.util.Arrays.equals(originalBytes, Files.readAllBytes(file)), "failed temp write keeps original and dirty");
            check(live.isWriteFailed(), "failed writer quarantined");
            try { live.credit(hive, 1); throw new AssertionError("quarantined mutation"); }
            catch (IllegalStateException expected) { }
            try { live.save(file.toFile()); throw new AssertionError("quarantined retry"); }
            catch (IllegalStateException expected) { }
            // The injected failure occurred before rename and bytes were compared above.
            live = HiveEconomyData.openExisting(file);
            check(live.refund(tx) && live.credit(hive, 5), "reapply after known pre-rename failure");
            live.save(file.toFile()); check(!live.isDirty(), "successful save clears dirty");
            HiveEconomyData again = HiveEconomyData.openExisting(file);
            check(again.available(hive) == 265 && again.held(hive) == 0, "atomic snapshot roundtrip");
            check(again.block(1).hive().equals(hive), "combined snapshot");
            check(again.credit(hive, 1), "pending write");
            try { again.save(dir.resolve("wrong.dat").toFile()); throw new AssertionError("wrong path"); }
            catch (IllegalStateException expected) { }
            check(again.isDirty() && !Files.exists(dir.resolve("wrong.dat")), "wrong path leaves dirty");
            Files.delete(file); Files.createDirectory(file);
            try { again.save(file.toFile()); throw new AssertionError("directory accepted"); }
            catch (IllegalStateException expected) { }
            check(again.isDirty() && Files.isDirectory(file), "failure preserves dirty and destination");
            failOpen(file); Files.delete(file);
            Path symlink = dir.resolve("link.dat"); Files.createSymbolicLink(symlink, dir.resolve("absent.dat"));
            failOpen(symlink); Files.delete(symlink);
            CompoundTag invalid = new CompoundTag(); invalid.put("data", new CompoundTag());
            NbtIo.writeCompressed(invalid, file.toFile()); failOpen(file);
            CompoundTag mismatched = new CompoundTag(); CompoundTag content = seed.save(new CompoundTag());
            content.getCompound("Treasury").put("Accounts", new net.minecraft.nbt.ListTag());
            mismatched.put("data", content); NbtIo.writeCompressed(mismatched, file.toFile()); failOpen(file);
            CompoundTag broken = new CompoundTag(); CompoundTag brokenContent = seed.save(new CompoundTag());
            brokenContent.getCompound("Migration").putLong("Remaining", 999);
            broken.put("data", brokenContent); NbtIo.writeCompressed(broken, file.toFile()); failOpen(file); Files.delete(file);
            System.out.println("HiveEconomyDataTest: PASS (fake NBT, real filesystem)");
        } finally {
            try (var paths = Files.walk(dir)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (IOException e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
