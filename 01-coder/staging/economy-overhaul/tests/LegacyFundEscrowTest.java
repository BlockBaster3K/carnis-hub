import com.carnis.mod.economy.LegacyFundEscrow;
import com.carnis.mod.economy.TreasuryLedger;
import java.util.List;
import java.util.UUID;

public final class LegacyFundEscrowTest {
    static void check(boolean b, String msg) { if (!b) throw new AssertionError(msg); }
    static void fails(Runnable task) {
        try { task.run(); throw new AssertionError("expected exception"); }
        catch (IllegalArgumentException expected) { }
    }
    public static void main(String[] args) {
        UUID a = UUID.randomUUID(), b = UUID.randomUUID(), overflow = UUID.randomUUID();
        TreasuryLedger t = new TreasuryLedger(); t.create(a, 0, 100); t.create(b, 0, 100); t.create(overflow, Long.MAX_VALUE, 0);
        LegacyFundEscrow e = new LegacyFundEscrow();
        check(e.allocate(t, "split-a", a, 1) == LegacyFundEscrow.AllocationResult.NOT_CAPTURED, "cannot allocate uncaptured");
        check(e.capture("dimension:overworld", 1000) == LegacyFundEscrow.CaptureResult.CAPTURED, "capture");
        check(e.capture("dimension:overworld", 1000) == LegacyFundEscrow.CaptureResult.ALREADY_CAPTURED, "same capture");
        check(e.capture("dimension:overworld", 1001) == LegacyFundEscrow.CaptureResult.CONFLICT, "different amount");
        check(e.capture("dimension:nether", 1000) == LegacyFundEscrow.CaptureResult.CONFLICT, "different source");
        check(e.allocate(t, "split-a", a, 300) == LegacyFundEscrow.AllocationResult.APPLIED, "allocate a");
        check(e.allocate(t, "split-a", a, 300) == LegacyFundEscrow.AllocationResult.ALREADY_APPLIED, "same allocation");
        check(e.allocate(t, "split-a", b, 300) == LegacyFundEscrow.AllocationResult.CONFLICT, "different hive");
        check(e.allocate(t, "split-a", a, 301) == LegacyFundEscrow.AllocationResult.CONFLICT, "different amount");
        check(e.allocate(t, "too-big", b, 701) == LegacyFundEscrow.AllocationResult.INSUFFICIENT, "no overdraft");
        check(e.allocate(t, "overflow", overflow, 1) == LegacyFundEscrow.AllocationResult.OVERFLOW, "overflow");
        check(e.remaining() == 700 && t.available(a) == 300 && t.available(b) == 0, "unchanged on failure");
        check(e.allocate(t, "split-b", b, 400) == LegacyFundEscrow.AllocationResult.APPLIED, "allocate b");
        var ts = t.snapshot(); var es = e.snapshot();
        t = TreasuryLedger.restore(ts.accounts(), ts.holds(), ts.imports()); e = LegacyFundEscrow.restore(es, t);
        check(e.remaining() == 300 && t.available(a) == 300 && t.available(b) == 400, "restore");
        check(e.allocate(t, "split-b", b, 400) == LegacyFundEscrow.AllocationResult.ALREADY_APPLIED, "restart idempotence");
        TreasuryLedger restored = t; LegacyFundEscrow.Snapshot good = e.snapshot();
        fails(() -> LegacyFundEscrow.restore(new LegacyFundEscrow.Snapshot(true, good.source(), 1000, 301, good.allocations()), restored));
        fails(() -> LegacyFundEscrow.restore(new LegacyFundEscrow.Snapshot(false, null, 0, 0, List.of()), restored));
        fails(() -> LegacyFundEscrow.restore(new LegacyFundEscrow.Snapshot(true, good.source(), 1000, 300,
                List.of(new LegacyFundEscrow.Allocation("split-a", b, 300), new LegacyFundEscrow.Allocation("split-b", b, 400))), restored));
        System.out.println("LegacyFundEscrowTest: PASS");
    }
}
