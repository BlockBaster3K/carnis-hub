import com.carnis.mod.economy.HiveOwnership;
import com.carnis.mod.economy.HiveOwnership.BlockKind;
import com.carnis.mod.economy.HiveOwnership.EntityKind;
import com.carnis.mod.economy.HiveOwnership.Resolution;
import java.util.List;
import java.util.UUID;

public final class HiveOwnershipTest {
    static void check(boolean value, String message) { if (!value) throw new AssertionError(message); }
    static void fails(Runnable task) {
        try { task.run(); throw new AssertionError("expected exception"); }
        catch (IllegalArgumentException expected) { }
    }
    public static void main(String[] args) {
        UUID a = UUID.randomUUID(), b = UUID.randomUUID(), block = UUID.randomUUID(), replacement = UUID.randomUUID();
        UUID nexus = UUID.randomUUID(), missing = UUID.randomUUID();
        HiveOwnership r = new HiveOwnership();
        check(r.createHive(a) && r.createHive(b) && !r.createHive(a), "hives");
        check(r.bindBlock(42L, block, a, BlockKind.HEART), "heart");
        check(r.bindBlock(42L, block, a, BlockKind.HEART), "idempotent");
        check(!r.bindBlock(42L, block, b, BlockKind.HEART), "no reassign");
        check(!r.bindBlock(43L, block, a, BlockKind.HEART), "no duplicate instance");
        check(!r.bindEntity(block, a, EntityKind.MEMBER), "block/entity UUID collision");
        fails(() -> r.bindEntity(nexus, missing, EntityKind.NEXUS));
        check(r.bindEntity(nexus, a, EntityKind.NEXUS), "nexus");
        check(!r.bindEntity(nexus, b, EntityKind.NEXUS), "nexus cannot change owner");
        check(r.resolve(List.of(a, a), true).equals(new HiveOwnership.Claim(Resolution.UNIQUE, a)), "same hive candidates");
        check(r.resolve(List.of(a, b), true).resolution() == Resolution.AMBIGUOUS, "overlap");
        check(r.resolve(List.of(a, b), false).resolution() == Resolution.AMBIGUOUS, "known overlap even when incomplete");
        check(r.resolve(List.of(a), false).resolution() == Resolution.INCOMPLETE, "unloaded cannot be guessed");
        check(r.resolve(List.of(), false).resolution() == Resolution.INCOMPLETE, "unknown is not empty");
        check(r.resolve(List.of(), true).resolution() == Resolution.NONE, "complete empty");
        fails(() -> r.resolve(List.of(missing), true));
        HiveOwnership copy = HiveOwnership.restore(r.snapshot());
        check(copy.block(42L).hive().equals(a) && copy.entity(nexus).hive().equals(a), "restore ownership");
        check(copy.heartPositions(a).equals(List.of(42L)) && copy.heartPositions(b).isEmpty(), "heart index restored and hive-isolated");
        check(!copy.removeBlock(42L, replacement), "stale removal fails");
        check(copy.removeBlock(42L, block) && copy.bindBlock(42L, replacement, b, BlockKind.ORGAN), "replacement after confirmed destruction");
        check(!copy.removeBlock(42L, block) && copy.block(42L).hive().equals(b), "old event cannot remove replacement");
        check(copy.heartPositions(a).isEmpty() && copy.heartPositions(b).isEmpty(), "heart index removes only verified heart");
        check(!copy.removeEntity(nexus, b) && copy.removeEntity(nexus, a), "entity removal guarded");
        check(copy.hasHive(a) && copy.hasHive(b), "hive survives lost centers");
        var binding = new HiveOwnership.BlockBinding(1L, block, a, BlockKind.HEART);
        fails(() -> HiveOwnership.restore(new HiveOwnership.Snapshot(List.of(a, a), List.of(), List.of())));
        fails(() -> HiveOwnership.restore(new HiveOwnership.Snapshot(List.of(a), List.of(binding, binding), List.of())));
        fails(() -> HiveOwnership.restore(new HiveOwnership.Snapshot(List.of(), List.of(binding), List.of())));
        fails(() -> HiveOwnership.restore(new HiveOwnership.Snapshot(List.of(a), List.of(binding), List.of(new HiveOwnership.EntityBinding(block, a, EntityKind.MEMBER)))));
        System.out.println("HiveOwnershipTest: PASS");
    }
}
