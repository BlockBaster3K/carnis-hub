import com.carnis.mod.economy.HiveEconomyData;
import com.carnis.mod.economy.HiveEconomyStore;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;
public final class HiveEconomyStoreTest {
    static void check(boolean v, String msg) { if (!v) throw new AssertionError(msg); }
    static void seed(Path file, UUID hive) throws IOException {
        Files.createDirectories(file.getParent());
        HiveEconomyData image = HiveEconomyData.emptyImage(); image.createHive(hive, 100);
        CompoundTag root = new CompoundTag(); root.put("data", image.save(new CompoundTag()));
        NbtIo.writeCompressed(root, file.toFile());
    }
    public static void main(String[] args) throws Exception {
        Path root = Files.createTempDirectory("carnis-store-test-");
        try {
            MinecraftServer server = new MinecraftServer(root);
            ServerLevel a = new ServerLevel(server, "overworld"), b = new ServerLevel(server, "DIM-1");
            try { HiveEconomyStore.attachExisting(a); throw new AssertionError("missing accepted"); }
            catch (IOException expected) { }
            check(a.getDataStorage().entries.isEmpty(), "no registration on missing file");
            UUID hiveA = UUID.randomUUID(), hiveB = UUID.randomUUID();
            Path fileA = root.resolve("data/carnis_hive_economy_v6.dat");
            Path fileB = root.resolve("DIM-1/data/carnis_hive_economy_v6.dat");
            seed(fileA, hiveA); seed(fileB, hiveB);
            server.sameThread = false;
            try { HiveEconomyStore.attachExisting(a); throw new AssertionError("wrong thread accepted"); }
            catch (IllegalStateException expected) { }
            server.sameThread = true;
            HiveEconomyData ea = HiveEconomyStore.attachExisting(a), eb = HiveEconomyStore.attachExisting(b);
            check(HiveEconomyStore.attachExisting(a) == ea, "cached");
            check(ea.hasHive(hiveA) && !ea.hasHive(hiveB) && eb.hasHive(hiveB) && !eb.hasHive(hiveA), "isolated dimensions");
            check(ea.credit(hiveA, 12), "credit"); ea.save(fileA.toFile());
            check(HiveEconomyData.openExisting(fileA).available(hiveA) == 12, "registered data persisted");
            ServerLevel fresh = new ServerLevel(server, "DIM-FRESH");
            HiveEconomyStore.openOrInitializeNewWorld(fresh);
            Path freshFile = root.resolve("DIM-FRESH/data/carnis_hive_economy_v6.dat");
            check(Files.exists(root.resolve("DIM-FRESH/data/carnis_hive_economy_v6.initialized")), "marker created");
            Files.delete(freshFile);
            ServerLevel reload = new ServerLevel(server, "DIM-FRESH");
            try { HiveEconomyStore.openOrInitializeNewWorld(reload); throw new AssertionError("missing initialized file recreated"); }
            catch (IOException expected) { }
            check(!Files.exists(freshFile), "missing initialized file remains missing");
            System.out.println("HiveEconomyStoreTest: PASS (stubbed server, fake NBT)");
        } finally {
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (IOException e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
