package com.carnis.mod.economy;

import java.util.HashMap;
import java.util.HashSet;
import java.util.Set;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;

/**
 * Starter-account ledger. The experimental natural-source adapter uses a
 * logical positional claim; it does not make world and ledger saves atomic.
 */
public final class HiveStarterJournal {
    public static final long INITIAL_GRANT = 150;
    public static final long MATURE_RESERVE = 100;
    public enum Stage { FOCUS, MATURE }
    public enum Result { APPLIED, ALREADY_APPLIED, CONFLICT, NO_HEART }
    public record Plan(UUID source, UUID hive, long position, UUID anchor) {
        public Plan {
            Objects.requireNonNull(source); Objects.requireNonNull(hive); Objects.requireNonNull(anchor);
            if (source.equals(hive) || source.equals(anchor) || hive.equals(anchor))
                throw new IllegalArgumentException("starter identities must differ");
        }
    }
    public record HeartOrigin(long position, UUID instance) {
        public HeartOrigin { Objects.requireNonNull(instance); }
    }
    public record Entry(Plan plan, Stage stage, List<HeartOrigin> hearts) {
        public Entry(Plan plan, Stage stage) { this(plan, stage, List.of()); }
        public Entry {
            Objects.requireNonNull(plan); Objects.requireNonNull(stage);
            hearts = List.copyOf(hearts);
            if (stage == Stage.FOCUS && !hearts.isEmpty() || new HashSet<>(hearts).size() != hearts.size())
                throw new IllegalArgumentException("invalid original heart provenance");
        }
    }
    private final Map<UUID, Entry> bySource = new HashMap<>();
    private final Map<UUID, UUID> byHive = new HashMap<>();
    private final Map<Long, UUID> byPosition = new HashMap<>();
    private final Map<UUID, UUID> byAnchor = new HashMap<>();
    private final Set<UUID> identities = new HashSet<>();
    private final Set<HeartOrigin> manualStarClaims = new HashSet<>();

    public Entry source(UUID source) { return bySource.get(Objects.requireNonNull(source)); }
    public Entry hive(UUID hive) { UUID source = byHive.get(Objects.requireNonNull(hive)); return source == null ? null : bySource.get(source); }
    public List<Entry> snapshot() { return List.copyOf(bySource.values()); }
    /** True only when no ID, location, account or binding is claimed. */
    boolean canStart(Plan p, HiveOwnership owners, TreasuryLedger ledger) {
        return !identities.contains(p.source()) && !identities.contains(p.hive()) && !identities.contains(p.anchor())
                && !byPosition.containsKey(p.position())
                && !owners.hasHive(p.hive()) && !ledger.contains(p.hive())
                && owners.block(p.position()) == null && !owners.instanceUsed(p.anchor());
    }
    void recordStarted(Plan p) { put(new Entry(p, Stage.FOCUS)); }
    private void put(Entry e) {
        Plan p = e.plan();
        if (identities.contains(p.source()) || identities.contains(p.hive()) || identities.contains(p.anchor())
                || byPosition.containsKey(p.position()))
            throw new IllegalArgumentException("duplicate starter claim");
        bySource.put(p.source(), e); byHive.put(p.hive(), p.source());
        byPosition.put(p.position(), p.source()); byAnchor.put(p.anchor(), p.source());
        identities.add(p.source()); identities.add(p.hive()); identities.add(p.anchor());
    }
    Result mature(UUID hive, long heartPos, UUID heartInstance, HiveOwnership owners, TreasuryLedger ledger) {
        Objects.requireNonNull(hive); Objects.requireNonNull(heartInstance);
        Entry entry = hive(hive);
        if (entry == null) return Result.CONFLICT;
        var heart = owners.block(heartPos);
        if (heart == null || heart.kind() != HiveOwnership.BlockKind.HEART || !heart.hive().equals(hive)
                || !heart.instance().equals(heartInstance)) return Result.NO_HEART;
        var origin = new HeartOrigin(heartPos, heartInstance);
        if (entry.hearts().contains(origin)) return Result.ALREADY_APPLIED;
        var hearts = new java.util.ArrayList<>(entry.hearts()); hearts.add(origin);
        if (entry.stage() == Stage.FOCUS) ledger.setReserve(hive, MATURE_RESERVE);
        bySource.put(entry.plan().source(), new Entry(entry.plan(), Stage.MATURE, hearts));
        return Result.APPLIED;
    }
    /** At-most-once manual star attempt; claim must be flushed before world effects. */
    public boolean claimManualStar(UUID hive, long pos, UUID instance) {
        var entry = hive(hive); var origin = new HeartOrigin(pos, instance);
        return entry != null && entry.hearts().contains(origin) && manualStarClaims.add(origin);
    }
    public boolean hasManualStarClaim(long pos, UUID instance) {
        return manualStarClaims.contains(new HeartOrigin(pos, instance));
    }
    public static HiveStarterJournal restore(List<Entry> entries, HiveOwnership owners, TreasuryLedger ledger) {
        Objects.requireNonNull(entries); Objects.requireNonNull(owners); Objects.requireNonNull(ledger);
        HiveStarterJournal journal = new HiveStarterJournal();
        for (Entry e : entries) {
            Objects.requireNonNull(e); var p = e.plan();
            if (!owners.hasHive(p.hive()) || !ledger.contains(p.hive())) throw new IllegalArgumentException("missing starter account");
            long expected = e.stage() == Stage.FOCUS ? 0 : MATURE_RESERVE;
            if (ledger.reserve(p.hive()) != expected) throw new IllegalArgumentException("wrong starter reserve");
            // A destroyed anchor or heart does not invalidate the enduring hive.
            journal.put(e);
        }
        return journal;
    }
}
