package com.carnis.mod.economy;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;

/**
 * Shared journal keyed by source entity UUID. This closes repeat-credit for the
 * same ID inside one ledger snapshot, but does not establish drop provenance,
 * Forge death-event finality, source lifetime, or cross-file crash atomicity.
 */
public final class PreyRegistry {
    public record Entry(UUID prey, PreyReceipt.Snapshot receipt) { }
    private final Map<UUID, PreyReceipt> receipts = new HashMap<>();

    public boolean awardKill(TreasuryLedger ledger, UUID prey, UUID hive, PreyYieldPolicy.Size size) {
        Objects.requireNonNull(ledger); Objects.requireNonNull(prey); Objects.requireNonNull(hive); Objects.requireNonNull(size);
        PreyReceipt r = receipts.get(prey);
        if (r != null && r.snapshot().size() != size) return false;
        if (r == null) r = new PreyReceipt(size);
        if (!r.awardKill(ledger, hive)) return false;
        receipts.put(prey, r); return true;
    }
    public boolean consume(TreasuryLedger ledger, UUID prey, UUID hive, PreyYieldPolicy.Size size, PreyYieldPolicy.Method method) {
        Objects.requireNonNull(ledger); Objects.requireNonNull(prey); Objects.requireNonNull(hive);
        Objects.requireNonNull(size); Objects.requireNonNull(method);
        PreyReceipt r = receipts.get(prey);
        if (r != null && r.snapshot().size() != size) return false;
        if (r == null) r = new PreyReceipt(size);
        if (!r.consume(ledger, hive, method)) return false;
        receipts.put(prey, r); return true;
    }
    public PreyReceipt.Snapshot get(UUID prey) {
        PreyReceipt r = receipts.get(Objects.requireNonNull(prey)); return r == null ? null : r.snapshot();
    }
    public List<Entry> snapshot() {
        List<Entry> result = new ArrayList<>(); receipts.forEach((id, r) -> result.add(new Entry(id, r.snapshot())));
        return List.copyOf(result);
    }
    public static PreyRegistry restore(List<Entry> entries, TreasuryLedger ledger) {
        Objects.requireNonNull(entries); Objects.requireNonNull(ledger);
        PreyRegistry result = new PreyRegistry();
        for (Entry e : entries) {
            Objects.requireNonNull(e); Objects.requireNonNull(e.prey());
            PreyReceipt r = PreyReceipt.restore(e.receipt());
            var s = r.snapshot();
            if (s.owner() == null || !ledger.contains(s.owner())) throw new IllegalArgumentException("orphan or empty prey receipt");
            if (result.receipts.putIfAbsent(e.prey(), r) != null) throw new IllegalArgumentException("duplicate prey");
        }
        return result;
    }
}
