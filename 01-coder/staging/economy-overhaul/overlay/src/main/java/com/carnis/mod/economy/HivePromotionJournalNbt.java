package com.carnis.mod.economy;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/** Internal codec. An enum value is not proof of the actual world state. */
final class HivePromotionJournalNbt {
    private HivePromotionJournalNbt() { }
    static ListTag save(HivePromotionJournal journal) {
        ListTag list = new ListTag();
        for (var e : journal.snapshot()) {
            var p = e.plan(); CompoundTag t = new CompoundTag();
            t.putUUID("Tx", p.tx()); t.putUUID("Hive", p.hive());
            t.putLong("ParentPos", p.parentPosition()); t.putUUID("ParentInstance", p.parentInstance());
            t.putLong("FirstPos", p.firstPosition()); t.putUUID("FirstInstance", p.firstInstance());
            t.putLong("SecondPos", p.secondPosition()); t.putUUID("SecondInstance", p.secondInstance());
            t.putUUID("Nexus", p.nexus()); t.putLong("Cost", p.cost()); t.putString("State", e.state().name()); list.add(t);
        }
        return list;
    }
    static HivePromotionJournal load(CompoundTag root, HiveOwnership owners, TreasuryLedger ledger) {
        if (!root.contains("Promotions", Tag.TAG_LIST)) throw new IllegalArgumentException("missing promotions");
        ListTag list = root.getList("Promotions", Tag.TAG_COMPOUND);
        if (!list.equals(root.get("Promotions"))) throw new IllegalArgumentException("invalid promotion list");
        List<HivePromotionJournal.Entry> entries = new ArrayList<>();
        for (int i = 0; i < list.size(); i++) {
            CompoundTag t = list.getCompound(i);
            var p = new HivePromotionJournal.Plan(uuid(t, "Tx"), uuid(t, "Hive"), number(t, "ParentPos"), uuid(t, "ParentInstance"),
                    number(t, "FirstPos"), uuid(t, "FirstInstance"), number(t, "SecondPos"), uuid(t, "SecondInstance"),
                    uuid(t, "Nexus"), number(t, "Cost"));
            if (!t.contains("State", Tag.TAG_STRING)) throw new IllegalArgumentException("missing promotion state");
            entries.add(new HivePromotionJournal.Entry(p, HivePromotionJournal.State.valueOf(t.getString("State"))));
        }
        return HivePromotionJournal.restore(entries, owners, ledger);
    }
    private static UUID uuid(CompoundTag tag, String key) {
        if (!tag.hasUUID(key)) throw new IllegalArgumentException("missing UUID: " + key);
        return tag.getUUID(key);
    }
    private static long number(CompoundTag tag, String key) {
        if (!tag.contains(key, Tag.TAG_LONG)) throw new IllegalArgumentException("missing number: " + key);
        return tag.getLong(key);
    }
}
