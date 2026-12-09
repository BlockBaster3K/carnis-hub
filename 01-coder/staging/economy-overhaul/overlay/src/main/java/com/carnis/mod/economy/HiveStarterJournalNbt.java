package com.carnis.mod.economy;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import java.util.ArrayList;
import java.util.List;
final class HiveStarterJournalNbt {
    private HiveStarterJournalNbt() { }
    static ListTag save(HiveStarterJournal journal) {
        ListTag list = new ListTag();
        for (var e : journal.snapshot()) {
            var p = e.plan(); CompoundTag t = new CompoundTag();
            t.putUUID("Source", p.source()); t.putUUID("Hive", p.hive()); t.putLong("Position", p.position());
            t.putUUID("Anchor", p.anchor()); t.putString("Stage", e.stage().name());
            ListTag hearts = new ListTag();
            for (var heart : e.hearts()) { CompoundTag item = new CompoundTag(); item.putLong("Pos", heart.position()); item.putUUID("Id", heart.instance()); hearts.add(item); }
            t.put("NaturalHearts", hearts); list.add(t);
        }
        return list;
    }
    static HiveStarterJournal load(CompoundTag root, HiveOwnership owners, TreasuryLedger ledger) {
        if (!root.contains("Starters", Tag.TAG_LIST)) throw new IllegalArgumentException("missing starter list");
        ListTag list = root.getList("Starters", Tag.TAG_COMPOUND);
        if (!list.equals(root.get("Starters"))) throw new IllegalArgumentException("invalid starter list");
        List<HiveStarterJournal.Entry> entries = new ArrayList<>();
        for (int i=0; i<list.size(); i++) {
            CompoundTag t = list.getCompound(i);
            if (!t.hasUUID("Source") || !t.hasUUID("Hive") || !t.hasUUID("Anchor")
                    || !t.contains("Position", Tag.TAG_LONG) || !t.contains("Stage", Tag.TAG_STRING))
                throw new IllegalArgumentException("invalid starter entry");
            var p = new HiveStarterJournal.Plan(t.getUUID("Source"), t.getUUID("Hive"), t.getLong("Position"), t.getUUID("Anchor"));
            List<HiveStarterJournal.HeartOrigin> hearts = new ArrayList<>();
            if (t.contains("NaturalHearts")) {
                if (!t.contains("NaturalHearts", Tag.TAG_LIST)) throw new IllegalArgumentException("invalid heart origins");
                ListTag found = t.getList("NaturalHearts", Tag.TAG_COMPOUND);
                if (!found.equals(t.get("NaturalHearts"))) throw new IllegalArgumentException("invalid heart origins list");
                for (int j=0; j<found.size(); j++) {
                    CompoundTag item = found.getCompound(j);
                    if (!item.contains("Pos", Tag.TAG_LONG) || !item.hasUUID("Id")) throw new IllegalArgumentException("invalid heart origin");
                    hearts.add(new HiveStarterJournal.HeartOrigin(item.getLong("Pos"), item.getUUID("Id")));
                }
            }
            entries.add(new HiveStarterJournal.Entry(p, HiveStarterJournal.Stage.valueOf(t.getString("Stage")), hearts));
        }
        return HiveStarterJournal.restore(entries, owners, ledger);
    }
}
