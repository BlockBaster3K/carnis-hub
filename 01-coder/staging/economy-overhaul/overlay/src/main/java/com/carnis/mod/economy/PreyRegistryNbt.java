package com.carnis.mod.economy;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import java.util.ArrayList;
import java.util.List;

/** Serialization only; ownership/provenance and receipt garbage collection remain unresolved. */
final class PreyRegistryNbt {
    private PreyRegistryNbt() { }
    static ListTag save(PreyRegistry registry) {
        ListTag list = new ListTag();
        for (var entry : registry.snapshot()) {
            var r = entry.receipt(); CompoundTag tag = new CompoundTag();
            tag.putUUID("Prey", entry.prey()); tag.putUUID("Hive", r.owner()); tag.putString("Size", r.size().name());
            tag.putLong("Paid", r.paid()); tag.putInt("Final", r.finalized() ? 1 : 0); list.add(tag);
        }
        return list;
    }
    static PreyRegistry load(CompoundTag root, TreasuryLedger ledger) {
        if (!root.contains("PreyReceipts", Tag.TAG_LIST)) throw new IllegalArgumentException("missing prey receipts");
        ListTag list = root.getList("PreyReceipts", Tag.TAG_COMPOUND);
        if (!list.equals(root.get("PreyReceipts"))) throw new IllegalArgumentException("invalid prey receipt list");
        List<PreyRegistry.Entry> entries = new ArrayList<>();
        for (int i = 0; i < list.size(); i++) {
            CompoundTag tag = list.getCompound(i);
            if (!tag.hasUUID("Prey") || !tag.hasUUID("Hive") || !tag.contains("Size", Tag.TAG_STRING)
                    || !tag.contains("Paid", Tag.TAG_LONG) || !tag.contains("Final", Tag.TAG_INT))
                throw new IllegalArgumentException("invalid prey receipt");
            int flag = tag.getInt("Final"); if (flag != 0 && flag != 1) throw new IllegalArgumentException("invalid prey final flag");
            var snapshot = new PreyReceipt.Snapshot(PreyYieldPolicy.Size.valueOf(tag.getString("Size")),
                    tag.getUUID("Hive"), tag.getLong("Paid"), flag == 1);
            entries.add(new PreyRegistry.Entry(tag.getUUID("Prey"), snapshot));
        }
        return PreyRegistry.restore(entries, ledger);
    }
}
