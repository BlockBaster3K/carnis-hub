package com.carnis.mod.economy;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;

/**
 * Journal for heart -> two hearts + nexus. PREPARED must be persisted before
 * world mutation. Live execution can settle after direct success or rollback;
 * after a restart, loaded objects alone are not durable recovery evidence.
 */
public final class HivePromotionJournal {
    public static final long INITIAL_NEXUS_COST = 200;
    public enum State { PREPARED, COMMITTED, ABORTED }
    public enum Evidence { TRANSFORMED, ORIGINAL_ONLY, UNKNOWN }
    public enum Result { APPLIED, ALREADY_APPLIED, CONFLICT, NO_FUNDS, NO_TRANSACTION, DEFER }
    public record Plan(UUID tx, UUID hive, long parentPosition, UUID parentInstance,
                       long firstPosition, UUID firstInstance, long secondPosition, UUID secondInstance,
                       UUID nexus, long cost) {
        public Plan {
            Objects.requireNonNull(tx); Objects.requireNonNull(hive); Objects.requireNonNull(parentInstance);
            Objects.requireNonNull(firstInstance); Objects.requireNonNull(secondInstance); Objects.requireNonNull(nexus);
            if (cost <= 0 || parentPosition == firstPosition || parentPosition == secondPosition || firstPosition == secondPosition
                    || Set.of(parentInstance, firstInstance, secondInstance, nexus).size() != 4)
                throw new IllegalArgumentException("invalid promotion plan");
        }
    }
    public record Entry(Plan plan, State state) {
        public Entry { Objects.requireNonNull(plan); Objects.requireNonNull(state); }
    }
    private final Map<UUID, Entry> entries = new HashMap<>();
    private final Map<UUID, UUID> pendingByHive = new HashMap<>();
    public boolean hasPendingForHive(UUID hive) { return pendingByHive.containsKey(Objects.requireNonNull(hive)); }

    public boolean contains(UUID tx) { return entries.containsKey(Objects.requireNonNull(tx)); }
    public Entry get(UUID tx) { return entries.get(Objects.requireNonNull(tx)); }
    public List<Entry> snapshot() { return List.copyOf(entries.values()); }
    public Result begin(Plan p, HiveOwnership owners, TreasuryLedger ledger) {
        Objects.requireNonNull(p); Objects.requireNonNull(owners); Objects.requireNonNull(ledger);
        Entry old = entries.get(p.tx());
        if (old != null) return old.plan().equals(p) && old.state() == State.PREPARED ? Result.ALREADY_APPLIED : Result.CONFLICT;
        if (p.cost() != INITIAL_NEXUS_COST || hasPendingForHive(p.hive()) || !owners.canPromote(p)
                || conflicts(p) || ledger.hold(p.tx()) != null) return Result.CONFLICT;
        if (!ledger.tryReserve(p.hive(), p.tx(), p.cost(), TreasuryLedger.Priority.GROWTH)) return Result.NO_FUNDS;
        entries.put(p.tx(), new Entry(p, State.PREPARED)); pendingByHive.put(p.hive(), p.tx()); return Result.APPLIED;
    }
    public Result finish(UUID tx, Evidence evidence, HiveOwnership owners, TreasuryLedger ledger) {
        Objects.requireNonNull(tx); Objects.requireNonNull(evidence); Objects.requireNonNull(owners); Objects.requireNonNull(ledger);
        Entry e = entries.get(tx); if (e == null) return Result.NO_TRANSACTION;
        if (e.state() == State.COMMITTED) return Result.ALREADY_APPLIED;
        if (e.state() != State.PREPARED) return Result.CONFLICT;
        if (evidence != Evidence.TRANSFORMED) return Result.DEFER;
        Plan p = e.plan();
        if (!matchingHold(ledger, p) || !owners.canPromote(p)) return Result.CONFLICT;
        owners.promote(p);
        if (!ledger.commit(tx)) throw new IllegalStateException("lost promotion hold");
        entries.put(tx, new Entry(p, State.COMMITTED)); pendingByHive.remove(p.hive(), tx); return Result.APPLIED;
    }
    public Result abort(UUID tx, Evidence evidence, TreasuryLedger ledger) {
        Objects.requireNonNull(tx); Objects.requireNonNull(evidence); Objects.requireNonNull(ledger);
        Entry e = entries.get(tx); if (e == null) return Result.NO_TRANSACTION;
        if (e.state() == State.ABORTED) return Result.ALREADY_APPLIED;
        if (e.state() != State.PREPARED) return Result.CONFLICT;
        if (evidence != Evidence.ORIGINAL_ONLY) return Result.DEFER;
        if (!matchingHold(ledger, e.plan())) return Result.CONFLICT;
        if (!ledger.refund(tx)) throw new IllegalStateException("lost promotion hold");
        entries.put(tx, new Entry(e.plan(), State.ABORTED)); pendingByHive.remove(e.plan().hive(), tx); return Result.APPLIED;
    }
    private static boolean matchingHold(TreasuryLedger ledger, Plan p) {
        var h = ledger.hold(p.tx()); return h != null && h.hive().equals(p.hive()) && h.amount() == p.cost();
    }
    /** Positions and instance IDs for pending plans cannot be reassigned concurrently. */
    public boolean claimsPosition(long pos) {
        return entries.values().stream().filter(e -> e.state() == State.PREPARED).anyMatch(e -> {
            Plan p = e.plan(); return pos == p.parentPosition() || pos == p.firstPosition() || pos == p.secondPosition();
        });
    }
    public boolean claimsBlock(long pos, UUID instance) {
        Objects.requireNonNull(instance);
        return entries.values().stream().filter(e -> e.state() == State.PREPARED).anyMatch(e -> {
            Plan p = e.plan(); return pos == p.parentPosition() || pos == p.firstPosition() || pos == p.secondPosition()
                    || instance.equals(p.parentInstance()) || instance.equals(p.firstInstance())
                    || instance.equals(p.secondInstance()) || instance.equals(p.nexus());
        });
    }
    public boolean claimsEntity(UUID id) {
        Objects.requireNonNull(id);
        return entries.values().stream().filter(e -> e.state() == State.PREPARED).anyMatch(e -> {
            Plan p = e.plan(); return id.equals(p.parentInstance()) || id.equals(p.firstInstance())
                    || id.equals(p.secondInstance()) || id.equals(p.nexus());
        });
    }
    private boolean conflicts(Plan plan) {
        return claimsBlock(plan.parentPosition(), plan.parentInstance()) || claimsBlock(plan.firstPosition(), plan.firstInstance())
                || claimsBlock(plan.secondPosition(), plan.secondInstance()) || claimsEntity(plan.nexus());
    }
    public static HivePromotionJournal restore(List<Entry> entries, HiveOwnership owners, TreasuryLedger ledger) {
        Objects.requireNonNull(entries); Objects.requireNonNull(owners); Objects.requireNonNull(ledger);
        HivePromotionJournal journal = new HivePromotionJournal();
        for (Entry e : entries) {
            Objects.requireNonNull(e); Plan p = e.plan();
            if (!owners.hasHive(p.hive()) || journal.contains(p.tx())) throw new IllegalArgumentException("invalid promotion hive or duplicate transaction");
            if (e.state() == State.PREPARED) {
                if (!matchingHold(ledger, p) || !owners.canPromote(p) || journal.conflicts(p)
                        || journal.pendingByHive.putIfAbsent(p.hive(), p.tx()) != null)
                    throw new IllegalArgumentException("invalid pending promotion");
            } else if (ledger.hold(p.tx()) != null) throw new IllegalArgumentException("finished promotion has a hold");
            journal.entries.put(p.tx(), e);
        }
        return journal;
    }
}
