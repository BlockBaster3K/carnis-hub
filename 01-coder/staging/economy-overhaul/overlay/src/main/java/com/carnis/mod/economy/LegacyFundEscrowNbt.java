package com.carnis.mod.economy;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import java.util.ArrayList;
import java.util.List;

/** Internal NBT codec. This does not itself freeze or inspect legacy storage. */
final class LegacyFundEscrowNbt {
    private LegacyFundEscrowNbt() { }
    static CompoundTag save(LegacyFundEscrow escrow) {
        var s = escrow.snapshot(); CompoundTag tag = new CompoundTag();
        tag.putInt("Captured", s.captured() ? 1 : 0);
        if (s.captured()) tag.putString("Source", s.source());
        tag.putLong("Initial", s.initial()); tag.putLong("Remaining", s.remaining());
        ListTag list = new ListTag();
        for (var a : s.allocations()) {
            CompoundTag item = new CompoundTag(); item.putString("Id", a.id()); item.putUUID("Hive", a.hive());
            item.putLong("Amount", a.amount()); list.add(item);
        }
        tag.put("Allocations", list); return tag;
    }
    static LegacyFundEscrow load(CompoundTag tag, TreasuryLedger ledger) {
        if (!tag.contains("Captured", Tag.TAG_INT) || !tag.contains("Initial", Tag.TAG_LONG)
                || !tag.contains("Remaining", Tag.TAG_LONG) || !tag.contains("Allocations", Tag.TAG_LIST))
            throw new IllegalArgumentException("invalid migration escrow");
        int flag = tag.getInt("Captured");
        if (flag != 0 && flag != 1) throw new IllegalArgumentException("invalid capture flag");
        if ((flag == 1) != tag.contains("Source", Tag.TAG_STRING)) throw new IllegalArgumentException("invalid migration source");
        ListTag entries = tag.getList("Allocations", Tag.TAG_COMPOUND);
        if (!entries.equals(tag.get("Allocations"))) throw new IllegalArgumentException("invalid allocation list");
        List<LegacyFundEscrow.Allocation> allocations = new ArrayList<>();
        for (int i = 0; i < entries.size(); i++) {
            CompoundTag item = entries.getCompound(i);
            if (!item.contains("Id", Tag.TAG_STRING) || !item.hasUUID("Hive") || !item.contains("Amount", Tag.TAG_LONG))
                throw new IllegalArgumentException("invalid allocation");
            allocations.add(new LegacyFundEscrow.Allocation(item.getString("Id"), item.getUUID("Hive"), item.getLong("Amount")));
        }
        var snapshot = new LegacyFundEscrow.Snapshot(flag == 1, flag == 1 ? tag.getString("Source") : null,
                tag.getLong("Initial"), tag.getLong("Remaining"), allocations);
        return LegacyFundEscrow.restore(snapshot, ledger);
    }
}
