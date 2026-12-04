import com.carnis.mod.economy.PreyReceipt;
import com.carnis.mod.economy.PreyRegistry;
import com.carnis.mod.economy.PreyYieldPolicy.Method;
import com.carnis.mod.economy.PreyYieldPolicy.Size;
import com.carnis.mod.economy.TreasuryLedger;
import java.util.List;
import java.util.UUID;
public final class PreyRegistryTest {
    static void check(boolean b, String msg) { if (!b) throw new AssertionError(msg); }
    static void fails(Runnable task) {
        try { task.run(); throw new AssertionError("expected exception"); }
        catch (IllegalArgumentException expected) { }
    }
    public static void main(String[] args) {
        UUID a = UUID.randomUUID(), b = UUID.randomUUID(), full = UUID.randomUUID();
        UUID cow = UUID.randomUUID(), direct = UUID.randomUUID(), failed = UUID.randomUUID();
        TreasuryLedger ledger = new TreasuryLedger();
        ledger.create(a, 0, 100); ledger.create(b, 0, 100); ledger.create(full, Long.MAX_VALUE, 100);
        PreyRegistry r = new PreyRegistry();
        check(r.awardKill(ledger, cow, a, Size.NORMAL) && ledger.available(a) == 5, "first kill");
        check(!r.awardKill(ledger, cow, a, Size.NORMAL), "kill replay");
        check(!r.consume(ledger, cow, b, Size.NORMAL, Method.MAW), "different hive");
        check(!r.consume(ledger, cow, a, Size.LARGE, Method.MAW), "size cannot change");
        check(!r.awardKill(ledger, failed, full, Size.NORMAL) && r.get(failed) == null, "failed credit no receipt");
        check(r.consume(ledger, cow, a, Size.NORMAL, Method.POOL) && ledger.available(a) == 30, "single full yield");
        check(!r.consume(ledger, cow, a, Size.NORMAL, Method.MAW), "no duplicate completion");
        check(r.consume(ledger, direct, b, Size.NORMAL, Method.MAW) && ledger.available(b) == 40, "direct consumption");
        var l = ledger.snapshot(); var journal = r.snapshot();
        ledger = TreasuryLedger.restore(l.accounts(), l.holds(), l.imports()); r = PreyRegistry.restore(journal, ledger);
        check(!r.consume(ledger, cow, a, Size.NORMAL, Method.POOL) && ledger.available(a) == 30, "restart replay");
        check(!r.awardKill(ledger, direct, b, Size.NORMAL), "no kill after direct consumption");
        var receipt = r.get(cow); TreasuryLedger restored = ledger;
        fails(() -> PreyRegistry.restore(List.of(new PreyRegistry.Entry(cow, receipt), new PreyRegistry.Entry(cow, receipt)), restored));
        fails(() -> PreyRegistry.restore(List.of(new PreyRegistry.Entry(UUID.randomUUID(), new PreyReceipt.Snapshot(Size.NORMAL, UUID.randomUUID(), 5, false))), restored));
        fails(() -> PreyRegistry.restore(List.of(new PreyRegistry.Entry(UUID.randomUUID(), new PreyReceipt.Snapshot(Size.NORMAL, null, 0, false))), restored));
        System.out.println("PreyRegistryTest: PASS");
    }
}
