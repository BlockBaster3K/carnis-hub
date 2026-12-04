package com.carnis.mod.economy;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;

/**
 * Draft isolated escrow for the old dimension-wide pool. The caller must first
 * freeze all legacy writers; otherwise capturing is not a safe migration.
 * Single server-thread and same-snapshot use only.
 */
public final class LegacyFundEscrow {
    static final String RECEIPT_PREFIX = "migration-global/";
    public enum CaptureResult { CAPTURED, ALREADY_CAPTURED, CONFLICT }
    public enum AllocationResult { APPLIED, ALREADY_APPLIED, CONFLICT, NOT_CAPTURED, INSUFFICIENT, OVERFLOW }
    public record Allocation(String id, UUID hive, long amount) { }
    public record Snapshot(boolean captured, String source, long initial, long remaining, List<Allocation> allocations) {
        public Snapshot { allocations = List.copyOf(allocations); }
    }
    private String source;
    private long initial;
    private long remaining;
    private final Map<String, Allocation> allocations = new HashMap<>();

    public CaptureResult capture(String source, long amount) {
        validId(source); nonnegative(amount);
        if (this.source != null) return this.source.equals(source) && initial == amount
                ? CaptureResult.ALREADY_CAPTURED : CaptureResult.CONFLICT;
        this.source = source; initial = remaining = amount;
        return CaptureResult.CAPTURED;
    }
    public boolean captured() { return source != null; }
    public long initial() { return initial; }
    public long remaining() { return remaining; }
    /** Transfer and receipt both belong in the same aggregate snapshot as the ledger. */
    public AllocationResult allocate(TreasuryLedger ledger, String id, UUID hive, long amount) {
        Objects.requireNonNull(ledger); validId(id); Objects.requireNonNull(hive); positive(amount);
        if (!captured()) return AllocationResult.NOT_CAPTURED;
        Allocation existing = allocations.get(id);
        if (existing != null) return existing.hive().equals(hive) && existing.amount() == amount
                ? AllocationResult.ALREADY_APPLIED : AllocationResult.CONFLICT;
        if (amount > remaining) return AllocationResult.INSUFFICIENT;
        String receipt = receipt(id);
        TreasuryLedger.ImportResult imported = ledger.importOnce(receipt, hive, amount);
        if (imported == TreasuryLedger.ImportResult.OVERFLOW) return AllocationResult.OVERFLOW;
        if (imported != TreasuryLedger.ImportResult.APPLIED)
            throw new IllegalStateException("Ledger/escrow receipt mismatch");
        remaining -= amount;
        allocations.put(id, new Allocation(id, hive, amount));
        return AllocationResult.APPLIED;
    }
    public Snapshot snapshot() { return new Snapshot(captured(), source, initial, remaining, new ArrayList<>(allocations.values())); }
    public static LegacyFundEscrow restore(Snapshot snapshot, TreasuryLedger ledger) {
        Objects.requireNonNull(snapshot); Objects.requireNonNull(ledger);
        LegacyFundEscrow escrow = new LegacyFundEscrow();
        if (!snapshot.captured()) {
            if (snapshot.source() != null || snapshot.initial() != 0 || snapshot.remaining() != 0 || !snapshot.allocations().isEmpty())
                throw new IllegalArgumentException("invalid empty escrow");
        } else {
            validId(snapshot.source()); nonnegative(snapshot.initial()); nonnegative(snapshot.remaining());
            if (snapshot.remaining() > snapshot.initial()) throw new IllegalArgumentException("escrow imbalance");
            escrow.source = snapshot.source(); escrow.initial = snapshot.initial(); escrow.remaining = snapshot.remaining();
        }
        long sum = 0;
        Map<String, TreasuryLedger.ImportSnapshot> receipts = new HashMap<>();
        for (var item : ledger.snapshot().imports()) {
            if (item.source().startsWith(RECEIPT_PREFIX)) receipts.put(item.source(), item);
        }
        for (Allocation a : snapshot.allocations()) {
            Objects.requireNonNull(a); validId(a.id()); Objects.requireNonNull(a.hive()); positive(a.amount());
            if (escrow.allocations.putIfAbsent(a.id(), a) != null) throw new IllegalArgumentException("duplicate allocation");
            if (a.amount() > Long.MAX_VALUE - sum) throw new IllegalArgumentException("allocation overflow");
            sum += a.amount();
            var received = receipts.remove(receipt(a.id()));
            if (received == null || !received.hive().equals(a.hive()) || received.amount() != a.amount())
                throw new IllegalArgumentException("allocation receipt mismatch");
        }
        if (!receipts.isEmpty() || sum != escrow.initial - escrow.remaining)
            throw new IllegalArgumentException("orphan receipt or escrow imbalance");
        return escrow;
    }
    static String receipt(String id) { validId(id); return RECEIPT_PREFIX + id; }
    private static void validId(String id) {
        Objects.requireNonNull(id);
        if (id.isBlank() || id.length() > 200) throw new IllegalArgumentException("invalid identifier");
    }
    private static void positive(long n) { if (n <= 0) throw new IllegalArgumentException("amount must be positive"); }
    private static void nonnegative(long n) { if (n < 0) throw new IllegalArgumentException("negative amount"); }
}
