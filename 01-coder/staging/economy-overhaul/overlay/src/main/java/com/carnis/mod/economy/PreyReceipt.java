package com.carnis.mod.economy;

import java.util.Objects;
import java.util.UUID;

/**
 * One prey's draft accounting state. The caller must persist this state with the
 * physical prey and its remains/drops, and solve cross-file crash recovery before
 * activating it. This class alone cannot prevent rewards from copied receipts.
 */
public final class PreyReceipt {
    public record Snapshot(PreyYieldPolicy.Size size, UUID owner, long paid, boolean finalized) { }
    private final PreyYieldPolicy.Size size;
    private UUID owner;
    private long paid;
    private boolean finalized;

    public PreyReceipt(PreyYieldPolicy.Size size) { this.size = Objects.requireNonNull(size); }
    public static PreyReceipt restore(Snapshot s) {
        Objects.requireNonNull(s);
        PreyReceipt result = new PreyReceipt(s.size());
        if (s.paid() < 0 || (s.owner() == null && (s.paid() != 0 || s.finalized()))
                || (s.owner() != null && s.paid() == 0)
                || (!s.finalized() && s.paid() != 0 && s.paid() != PreyYieldPolicy.killAdvance(s.size())))
            throw new IllegalArgumentException("invalid prey receipt");
        if (s.finalized()) {
            boolean valid = false;
            for (PreyYieldPolicy.Method method : PreyYieldPolicy.Method.values())
                valid |= s.paid() == PreyYieldPolicy.total(s.size(), method);
            if (!valid) throw new IllegalArgumentException("invalid final yield");
        }
        result.owner = s.owner(); result.paid = s.paid(); result.finalized = s.finalized();
        return result;
    }
    public Snapshot snapshot() { return new Snapshot(size, owner, paid, finalized); }
    public boolean awardKill(TreasuryLedger ledger, UUID hive) {
        Objects.requireNonNull(ledger); Objects.requireNonNull(hive);
        if (finalized || paid != 0 || owner != null) return false;
        long amount = PreyYieldPolicy.killAdvance(size);
        if (!ledger.credit(hive, amount)) return false;
        owner = hive; paid = amount;
        return true;
    }
    /** First valid claimant owns the complete yield; another hive cannot claim the remainder. */
    public boolean consume(TreasuryLedger ledger, UUID hive, PreyYieldPolicy.Method method) {
        Objects.requireNonNull(ledger); Objects.requireNonNull(hive); Objects.requireNonNull(method);
        if (finalized || (owner != null && !owner.equals(hive))) return false;
        long amount = PreyYieldPolicy.remaining(size, method, paid);
        if (amount > 0 && !ledger.credit(hive, amount)) return false;
        owner = hive; paid += amount; finalized = true;
        return true;
    }
}
