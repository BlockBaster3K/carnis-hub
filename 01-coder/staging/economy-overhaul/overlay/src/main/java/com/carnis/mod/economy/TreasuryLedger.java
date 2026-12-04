package com.carnis.mod.economy;

import java.util.ArrayList;
import java.util.Collection;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;

/**
 * Per-hive accounting kernel, deliberately independent of Minecraft.
 * All access must occur on the owning server thread. This is NOT an activated
 * game economy: ownership, migration and event integration are separate work.
 */
public final class TreasuryLedger {
    public enum Priority { GROWTH, EMERGENCY }
    public enum ImportResult { APPLIED, ALREADY_APPLIED, CONFLICT, OVERFLOW }
    public record AccountSnapshot(UUID hive, long available, long reserve) { }
    public record HoldSnapshot(UUID transaction, UUID hive, long amount) { }
    public record ImportSnapshot(String source, UUID hive, long amount) { }
    public record Snapshot(List<AccountSnapshot> accounts, List<HoldSnapshot> holds, List<ImportSnapshot> imports) {
        public Snapshot {
            accounts = List.copyOf(accounts);
            holds = List.copyOf(holds);
            imports = List.copyOf(imports);
        }
    }
    private static final class Account {
        long available;
        long held;
        long reserve;
        Account(long available, long reserve) { this.available = available; this.reserve = reserve; }
    }
    private record Hold(UUID hive, long amount) { }
    private final Map<UUID, Account> accounts = new HashMap<>();
    private final Map<UUID, Hold> holds = new HashMap<>();
    private final Map<String, ImportSnapshot> imports = new HashMap<>();

    public boolean create(UUID hive, long initial, long reserve) {
        Objects.requireNonNull(hive, "hive");
        nonnegative(initial); nonnegative(reserve);
        if (accounts.containsKey(hive)) return false;
        accounts.put(hive, new Account(initial, reserve));
        return true;
    }
    public boolean contains(UUID hive) { return accounts.containsKey(Objects.requireNonNull(hive)); }
    public long available(UUID hive) { return account(hive).available; }
    public long held(UUID hive) { return account(hive).held; }
    public long reserve(UUID hive) { return account(hive).reserve; }
    public HoldSnapshot hold(UUID transaction) {
        Hold h = holds.get(Objects.requireNonNull(transaction));
        return h == null ? null : new HoldSnapshot(transaction, h.hive(), h.amount());
    }
    public void setReserve(UUID hive, long value) { nonnegative(value); account(hive).reserve = value; }

    /** Reject overflow instead of silently destroying newly earned biomass. */
    public boolean credit(UUID hive, long amount) {
        positive(amount);
        Account a = account(hive);
        if (amount > Long.MAX_VALUE - a.available - a.held) return false;
        a.available += amount;
        return true;
    }
    /**
     * Idempotent credit of one immutable legacy source. The receipt and balance
     * share the same snapshot. Callers MUST disable all old writers first and
     * supply a permanent unique source key; cross-file crashes and migration of
     * the source itself are not solved by this method.
     */
    public ImportResult importOnce(String source, UUID hive, long amount) {
        requireSource(source); nonnegative(amount); Account a = account(hive);
        ImportSnapshot existing = imports.get(source);
        if (existing != null) return existing.hive().equals(hive) && existing.amount() == amount
                ? ImportResult.ALREADY_APPLIED : ImportResult.CONFLICT;
        if (amount > Long.MAX_VALUE - a.available - a.held) return ImportResult.OVERFLOW;
        a.available += amount;
        imports.put(source, new ImportSnapshot(source, hive, amount));
        return ImportResult.APPLIED;
    }
    /** Reserving moves funds from available to held; no cross-hive fallback. */
    public boolean tryReserve(UUID hive, UUID transaction, long amount, Priority priority) {
        Objects.requireNonNull(transaction, "transaction"); Objects.requireNonNull(priority, "priority");
        positive(amount);
        Account a = account(hive);
        if (holds.containsKey(transaction) || amount > a.available) return false;
        if (priority == Priority.GROWTH && a.available - amount < a.reserve) return false;
        a.available -= amount;
        a.held += amount;
        holds.put(transaction, new Hold(hive, amount));
        return true;
    }
    /** Commit destroys reserved biomass only after the world action succeeds. */
    public boolean commit(UUID transaction) {
        Hold h = holds.remove(Objects.requireNonNull(transaction));
        if (h == null) return false;
        account(h.hive()).held -= h.amount();
        return true;
    }
    /** Refund after failure. Held funds are included in overflow checks on credit. */
    public boolean refund(UUID transaction) {
        Hold h = holds.remove(Objects.requireNonNull(transaction));
        if (h == null) return false;
        Account a = account(h.hive());
        a.held -= h.amount();
        a.available += h.amount();
        return true;
    }
    public Snapshot snapshot() {
        List<AccountSnapshot> as = new ArrayList<>();
        accounts.forEach((id, a) -> as.add(new AccountSnapshot(id, a.available, a.reserve)));
        List<HoldSnapshot> hs = new ArrayList<>();
        holds.forEach((id, h) -> hs.add(new HoldSnapshot(id, h.hive(), h.amount())));
        return new Snapshot(as, hs, new ArrayList<>(imports.values()));
    }
    /** Reject duplicate, dangling or overflowing records rather than losing funds. */
    public static TreasuryLedger restore(Collection<AccountSnapshot> accounts, Collection<HoldSnapshot> holds) {
        return restore(accounts, holds, List.of());
    }
    public static TreasuryLedger restore(Collection<AccountSnapshot> accounts, Collection<HoldSnapshot> holds,
                                         Collection<ImportSnapshot> imports) {
        TreasuryLedger ledger = new TreasuryLedger();
        for (AccountSnapshot a : accounts) {
            Objects.requireNonNull(a);
            if (!ledger.create(a.hive(), a.available(), a.reserve()))
                throw new IllegalArgumentException("duplicate hive");
        }
        Set<UUID> seen = new HashSet<>();
        for (HoldSnapshot h : holds) {
            Objects.requireNonNull(h); Objects.requireNonNull(h.transaction()); positive(h.amount());
            if (!seen.add(h.transaction())) throw new IllegalArgumentException("duplicate transaction");
            Account a = ledger.account(h.hive());
            if (h.amount() > Long.MAX_VALUE - a.available - a.held)
                throw new IllegalArgumentException("total balance overflow");
            a.held += h.amount();
            ledger.holds.put(h.transaction(), new Hold(h.hive(), h.amount()));
        }
        for (ImportSnapshot item : imports) {
            Objects.requireNonNull(item); requireSource(item.source()); nonnegative(item.amount());
            ledger.account(item.hive());
            if (ledger.imports.putIfAbsent(item.source(), item) != null)
                throw new IllegalArgumentException("duplicate import receipt");
        }
        return ledger;
    }
    private static void requireSource(String source) {
        Objects.requireNonNull(source, "source");
        if (source.isBlank() || source.length() > 256) throw new IllegalArgumentException("invalid source key");
    }
    private Account account(UUID hive) {
        Account a = accounts.get(Objects.requireNonNull(hive, "hive"));
        if (a == null) throw new IllegalArgumentException("unknown hive: " + hive);
        return a;
    }
    private static void nonnegative(long n) { if (n < 0) throw new IllegalArgumentException("negative amount"); }
    private static void positive(long n) { if (n <= 0) throw new IllegalArgumentException("amount must be positive"); }
}
