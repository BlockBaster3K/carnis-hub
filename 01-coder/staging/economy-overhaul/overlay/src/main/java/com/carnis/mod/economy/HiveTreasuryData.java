package com.carnis.mod.economy;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.world.level.saveddata.SavedData;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Inactive persistence adapter: no existing game handler reads or writes this yet. */
public final class HiveTreasuryData extends SavedData {
    private static final int VERSION = 1;
    private TreasuryLedger ledger = new TreasuryLedger();

    private String loadFailure;
    /** False means the parsed record is quarantined and must never be used or saved. */
    public boolean isHealthy() { return loadFailure == null; }
    public String loadFailure() { return loadFailure; }
    private void requireHealthy() {
        if (!isHealthy()) throw new IllegalStateException("quarantined economy data: " + loadFailure);
    }
    public static HiveTreasuryData load(CompoundTag root) {
        try { return loadChecked(root); }
        catch (RuntimeException invalid) {
            HiveTreasuryData quarantine = new HiveTreasuryData();
            quarantine.loadFailure = invalid.toString();
            return quarantine;
        }
    }
    private static HiveTreasuryData loadChecked(CompoundTag root) {
        if (!root.contains("Version", Tag.TAG_INT) || root.getInt("Version") != VERSION
                || !root.contains("Accounts", Tag.TAG_LIST) || !root.contains("Holds", Tag.TAG_LIST)
                || !root.contains("Imports", Tag.TAG_LIST))
            throw new IllegalArgumentException("Unsupported or invalid treasury data");
        List<TreasuryLedger.AccountSnapshot> accounts = new ArrayList<>();
        ListTag accountTags = root.getList("Accounts", Tag.TAG_COMPOUND);
        if (!root.getList("Accounts", Tag.TAG_COMPOUND).equals(root.get("Accounts")))
            throw new IllegalArgumentException("Invalid accounts list");
        for (int i = 0; i < accountTags.size(); i++) {
            CompoundTag tag = accountTags.getCompound(i);
            requireUuid(tag, "Hive"); requireLong(tag, "Available"); requireLong(tag, "Reserve");
            accounts.add(new TreasuryLedger.AccountSnapshot(tag.getUUID("Hive"), tag.getLong("Available"), tag.getLong("Reserve")));
        }
        List<TreasuryLedger.HoldSnapshot> holds = new ArrayList<>();
        ListTag holdTags = root.getList("Holds", Tag.TAG_COMPOUND);
        if (!holdTags.equals(root.get("Holds"))) throw new IllegalArgumentException("Invalid holds list");
        for (int i = 0; i < holdTags.size(); i++) {
            CompoundTag tag = holdTags.getCompound(i);
            requireUuid(tag, "Transaction"); requireUuid(tag, "Hive"); requireLong(tag, "Amount");
            holds.add(new TreasuryLedger.HoldSnapshot(tag.getUUID("Transaction"), tag.getUUID("Hive"), tag.getLong("Amount")));
        }
        List<TreasuryLedger.ImportSnapshot> imports = new ArrayList<>();
        ListTag importTags = root.getList("Imports", Tag.TAG_COMPOUND);
        if (!importTags.equals(root.get("Imports"))) throw new IllegalArgumentException("Invalid imports list");
        for (int i = 0; i < importTags.size(); i++) {
            CompoundTag tag = importTags.getCompound(i);
            if (!tag.contains("Source", Tag.TAG_STRING)) throw new IllegalArgumentException("Missing source");
            requireUuid(tag, "Hive"); requireLong(tag, "Amount");
            imports.add(new TreasuryLedger.ImportSnapshot(tag.getString("Source"), tag.getUUID("Hive"), tag.getLong("Amount")));
        }
        HiveTreasuryData data = new HiveTreasuryData();
        data.ledger = TreasuryLedger.restore(accounts, holds, imports);
        return data;
    }
    private static void requireUuid(CompoundTag tag, String key) {
        if (!tag.hasUUID(key)) throw new IllegalArgumentException("Missing UUID: " + key);
    }
    private static void requireLong(CompoundTag tag, String key) {
        if (!tag.contains(key, Tag.TAG_LONG)) throw new IllegalArgumentException("Missing long: " + key);
    }
    @Override public CompoundTag save(CompoundTag root) {
        requireHealthy();
        root.putInt("Version", VERSION);
        ListTag accounts = new ListTag();
        for (var a : ledger.snapshot().accounts()) {
            CompoundTag tag = new CompoundTag();
            tag.putUUID("Hive", a.hive()); tag.putLong("Available", a.available()); tag.putLong("Reserve", a.reserve());
            accounts.add(tag);
        }
        ListTag holds = new ListTag();
        for (var h : ledger.snapshot().holds()) {
            CompoundTag tag = new CompoundTag();
            tag.putUUID("Transaction", h.transaction()); tag.putUUID("Hive", h.hive()); tag.putLong("Amount", h.amount());
            holds.add(tag);
        }
        ListTag imports = new ListTag();
        for (var item : ledger.snapshot().imports()) {
            CompoundTag tag = new CompoundTag(); tag.putString("Source", item.source());
            tag.putUUID("Hive", item.hive()); tag.putLong("Amount", item.amount()); imports.add(tag);
        }
        root.put("Accounts", accounts); root.put("Holds", holds); root.put("Imports", imports);
        return root;
    }
    public boolean create(UUID hive, long initial, long reserve) {
        requireHealthy(); boolean result = ledger.create(hive, initial, reserve); if (result) setDirty(); return result;
    }
    public boolean contains(UUID hive) { requireHealthy(); return ledger.contains(hive); }
    public long available(UUID hive) { requireHealthy(); return ledger.available(hive); }
    public long held(UUID hive) { requireHealthy(); return ledger.held(hive); }
    public long reserve(UUID hive) { requireHealthy(); return ledger.reserve(hive); }
    public void setReserve(UUID hive, long value) { requireHealthy(); ledger.setReserve(hive, value); setDirty(); }
    public boolean credit(UUID hive, long amount) {
        requireHealthy(); boolean result = ledger.credit(hive, amount); if (result) setDirty(); return result;
    }
    public TreasuryLedger.ImportResult importOnce(String source, UUID hive, long amount) {
        requireHealthy(); var result = ledger.importOnce(source, hive, amount);
        if (result == TreasuryLedger.ImportResult.APPLIED) setDirty();
        return result;
    }
    public boolean tryReserve(UUID hive, UUID tx, long amount, TreasuryLedger.Priority priority) {
        requireHealthy(); boolean result = ledger.tryReserve(hive, tx, amount, priority); if (result) setDirty(); return result;
    }
    public boolean commit(UUID tx) { requireHealthy(); boolean result = ledger.commit(tx); if (result) setDirty(); return result; }
    public boolean refund(UUID tx) { requireHealthy(); boolean result = ledger.refund(tx); if (result) setDirty(); return result; }
    public TreasuryLedger.Snapshot snapshot() { requireHealthy(); return ledger.snapshot(); }
    TreasuryLedger ledgerForAggregate() { requireHealthy(); return ledger; }
}
