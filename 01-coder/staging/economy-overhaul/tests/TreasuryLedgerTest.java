import com.carnis.mod.economy.PreyYieldPolicy;
import com.carnis.mod.economy.PreyReceipt;
import com.carnis.mod.economy.PreyYieldPolicy.Method;
import com.carnis.mod.economy.PreyYieldPolicy.Size;
import com.carnis.mod.economy.TreasuryLedger;
import com.carnis.mod.economy.TreasuryLedger.Priority;
import java.util.List;
import java.util.UUID;

public final class TreasuryLedgerTest {
    static void check(boolean ok, String message) { if (!ok) throw new AssertionError(message); }
    static void fails(Runnable task) {
        try { task.run(); throw new AssertionError("expected exception"); }
        catch (IllegalArgumentException expected) { }
    }
    public static void main(String[] args) {
        UUID a = UUID.randomUUID(), b = UUID.randomUUID(), t = UUID.randomUUID();
        TreasuryLedger l = new TreasuryLedger();
        check(l.create(a, 130, 100) && l.create(b, 50, 100), "create");
        check(!l.create(a, 500, 0), "duplicate create");
        check(!l.tryReserve(a, t, 31, Priority.GROWTH), "growth reserve");
        check(l.tryReserve(a, t, 30, Priority.GROWTH), "growth exact reserve");
        check(l.available(a) == 100 && l.held(a) == 30 && l.available(b) == 50, "isolated hold");
        check(!l.tryReserve(b, t, 1, Priority.EMERGENCY), "duplicate hold id");
        TreasuryLedger.Snapshot snap = l.snapshot();
        l = TreasuryLedger.restore(snap.accounts(), snap.holds(), snap.imports());
        check(l.held(a) == 30 && l.refund(t) && l.available(a) == 130 && !l.refund(t), "snapshot and refund once");
        check(l.tryReserve(b, t, 50, Priority.EMERGENCY) && l.commit(t), "emergency commit");
        check(!l.commit(t) && l.available(b) == 0 && l.held(b) == 0, "commit once");
        UUID c = UUID.randomUUID(), h = UUID.randomUUID();
        check(l.create(c, Long.MAX_VALUE, 0), "large balance");
        check(l.tryReserve(c, h, 7, Priority.EMERGENCY), "large hold");
        check(!l.credit(c, 1) && l.refund(h) && l.available(c) == Long.MAX_VALUE, "no refund overflow");
        TreasuryLedger invalid = l;
        fails(() -> invalid.credit(a, 0));
        fails(() -> TreasuryLedger.restore(List.of(new TreasuryLedger.AccountSnapshot(a, 1, 0), new TreasuryLedger.AccountSnapshot(a, 2, 0)), List.of()));
        fails(() -> TreasuryLedger.restore(List.of(), List.of(new TreasuryLedger.HoldSnapshot(t, a, 1))));
        fails(() -> TreasuryLedger.restore(List.of(new TreasuryLedger.AccountSnapshot(a, Long.MAX_VALUE, 0)), List.of(new TreasuryLedger.HoldSnapshot(t, a, 1))));
        check(PreyYieldPolicy.killAdvance(Size.NORMAL) == 5, "cow kill");
        check(PreyYieldPolicy.remaining(Size.NORMAL, Method.FEEDING, 5) == 15, "cow feeding");
        check(PreyYieldPolicy.remaining(Size.NORMAL, Method.POOL, 5) == 25, "cow pool");
        check(PreyYieldPolicy.remaining(Size.NORMAL, Method.MAW, 5) == 35, "cow maw");
        check(PreyYieldPolicy.remaining(Size.NORMAL, Method.BASIN, 30) == 0, "no extra yield");
        for (Size size : Size.values()) for (Method method : Method.values())
            check(PreyYieldPolicy.killAdvance(size) <= PreyYieldPolicy.total(size, method), "advance exceeds total");
        UUID hive = UUID.randomUUID(), other = UUID.randomUUID();
        TreasuryLedger rewards = new TreasuryLedger();
        rewards.create(hive, 0, 0); rewards.create(other, 0, 0);
        PreyReceipt cow = new PreyReceipt(Size.NORMAL);
        check(cow.awardKill(rewards, hive) && !cow.awardKill(rewards, hive), "kill only once");
        cow = PreyReceipt.restore(cow.snapshot());
        check(!cow.consume(rewards, other, Method.MAW), "other hive cannot claim already paid prey");
        check(cow.consume(rewards, hive, Method.POOL) && rewards.available(hive) == 30, "kill plus pool total");
        check(!cow.consume(rewards, hive, Method.MAW), "consumed once");
        cow = PreyReceipt.restore(cow.snapshot());
        check(!cow.awardKill(rewards, hive) && !cow.consume(rewards, hive, Method.POOL), "consumed state restored");
        PreyReceipt direct = new PreyReceipt(Size.NORMAL);
        check(direct.consume(rewards, other, Method.MAW) && rewards.available(other) == 40, "direct maw");
        rewards.create(c, Long.MAX_VALUE, 0);
        PreyReceipt full = new PreyReceipt(Size.NORMAL);
        check(!full.awardKill(rewards, c) && full.snapshot().owner() == null, "overflow leaves receipt unchanged");
        fails(() -> PreyReceipt.restore(new PreyReceipt.Snapshot(Size.NORMAL, hive, 7, false)));
        UUID migrated = UUID.randomUUID();
        rewards.create(migrated, 0, 100);
        check(rewards.importOnce("legacy:heart:one", migrated, 300) == TreasuryLedger.ImportResult.APPLIED, "import");
        var migrationSnapshot = rewards.snapshot();
        rewards = TreasuryLedger.restore(migrationSnapshot.accounts(), migrationSnapshot.holds(), migrationSnapshot.imports());
        check(rewards.importOnce("legacy:heart:one", migrated, 300) == TreasuryLedger.ImportResult.ALREADY_APPLIED
                && rewards.available(migrated) == 300, "idempotent after restart");
        check(rewards.importOnce("legacy:heart:one", migrated, 301) == TreasuryLedger.ImportResult.CONFLICT, "different amount conflicts");
        check(rewards.importOnce("legacy:heart:one", other, 300) == TreasuryLedger.ImportResult.CONFLICT, "different owner conflicts");
        check(rewards.importOnce("legacy:zero", migrated, 0) == TreasuryLedger.ImportResult.APPLIED, "zero import recorded");
        check(rewards.importOnce("legacy:overflow", c, 1) == TreasuryLedger.ImportResult.OVERFLOW, "overflow not imported");
        check(rewards.importOnce("legacy:overflow", migrated, 1) == TreasuryLedger.ImportResult.APPLIED, "overflow leaves no receipt");
        fails(() -> TreasuryLedger.restore(List.of(new TreasuryLedger.AccountSnapshot(migrated, 3, 0)), List.of(),
                List.of(new TreasuryLedger.ImportSnapshot("same", migrated, 3), new TreasuryLedger.ImportSnapshot("same", migrated, 3))));
        System.out.println("TreasuryLedgerTest: PASS");
    }
}
