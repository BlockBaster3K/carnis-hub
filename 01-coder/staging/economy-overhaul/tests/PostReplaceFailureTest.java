import com.carnis.mod.economy.HiveEconomyData;
import com.carnis.mod.economy.HiveOwnership;
import com.carnis.mod.economy.HivePromotionJournal;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.Permission;
import java.io.IOException;
import java.util.UUID;
/** Java 17-only injected directory-open failure after the atomic move. */
@SuppressWarnings("removal")
public final class PostReplaceFailureTest {
    static void check(boolean v, String s) { if (!v) throw new AssertionError(s); }
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("carnis-post-rename-").toAbsolutePath();
        try {
            Path file = dir.resolve("economy.dat"); UUID hive = UUID.randomUUID(), parent = UUID.randomUUID();
            HiveEconomyData seed = HiveEconomyData.emptyImage(); seed.createHive(hive, 100); seed.credit(hive, 500);
            seed.bindBlock(1, parent, hive, HiveOwnership.BlockKind.HEART);
            HiveEconomyData live = HiveEconomyData.bootstrapNew(file, seed);
            var plan = new HivePromotionJournal.Plan(UUID.randomUUID(),hive,1,parent,2,UUID.randomUUID(),3,UUID.randomUUID(),UUID.randomUUID(),200);
            SecurityManager before = System.getSecurityManager();
            try {
                System.setSecurityManager(new SecurityManager() {
                    @Override public void checkPermission(Permission permission) { }
                    @Override public void checkRead(String path) {
                        if (Path.of(path).toAbsolutePath().normalize().equals(dir))
                            throw new SecurityException("injected directory sync failure");
                    }
                });
                try { live.preparePromotionDurably(plan); throw new AssertionError("failure not surfaced"); }
                catch (IllegalStateException expected) { }
            } finally { System.setSecurityManager(before); }
            check(live.isWriteFailed() && live.isDirty(), "writer quarantined");
            HiveEconomyData disk = HiveEconomyData.openExisting(file);
            check(disk.promotion(plan.tx()) != null && disk.held(hive) == 200, "rename completed before injected failure");
            try { live.abortPromotion(plan.tx(), HivePromotionJournal.Evidence.ORIGINAL_ONLY); throw new AssertionError("quarantine bypass"); }
            catch (IllegalStateException expected) { }
            System.out.println("PostReplaceFailureTest: PASS (injected directory-open failure; fake NBT)");
        } finally {
            try (var paths = Files.walk(dir)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (IOException e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
