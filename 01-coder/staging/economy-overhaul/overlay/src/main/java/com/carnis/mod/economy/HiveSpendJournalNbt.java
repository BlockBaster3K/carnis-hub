package com.carnis.mod.economy;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import java.util.ArrayList;
import java.util.List;
final class HiveSpendJournalNbt {
    private HiveSpendJournalNbt() { }
    static ListTag save(HiveSpendJournal journal) {
        ListTag result = new ListTag();
        for (var e : journal.snapshot()) {
            var p = e.plan(); CompoundTag tag = new CompoundTag();
            tag.putUUID("Tx", p.transaction()); tag.putUUID("Hive", p.hive()); tag.putString("Action", p.action().name());
            tag.putLong("Cost", p.cost()); tag.putString("State", e.state().name());
            if (p.targetPosition() != null) { tag.putLong("TargetPos", p.targetPosition()); tag.putUUID("TargetInstance", p.targetInstance()); }
            if (p.sourcePosition() != null) { tag.putLong("SourcePos", p.sourcePosition()); tag.putUUID("SourceInstance", p.sourceInstance()); }
            result.add(tag);
        }
        return result;
    }
    static HiveSpendJournal load(CompoundTag root, TreasuryLedger ledger) {
        if (!root.contains("Spends", Tag.TAG_LIST)) throw new IllegalArgumentException("missing spend records");
        ListTag list = root.getList("Spends", Tag.TAG_COMPOUND);
        if (!list.equals(root.get("Spends"))) throw new IllegalArgumentException("invalid spend list");
        List<HiveSpendJournal.Entry> entries = new ArrayList<>();
        for (int i = 0; i < list.size(); i++) {
            CompoundTag t = list.getCompound(i);
            if (!t.hasUUID("Tx") || !t.hasUUID("Hive") || !t.contains("Action", Tag.TAG_STRING)
                    || !t.contains("Cost", Tag.TAG_LONG) || !t.contains("State", Tag.TAG_STRING))
                throw new IllegalArgumentException("invalid spend entry");
            boolean hasPos = t.contains("TargetPos"), hasInstance = t.contains("TargetInstance");
            if (hasPos != hasInstance || (hasPos && (!t.contains("TargetPos", Tag.TAG_LONG) || !t.hasUUID("TargetInstance"))))
                throw new IllegalArgumentException("invalid spend target");
            boolean hasSource = t.contains("SourcePos"), hasSourceInstance = t.contains("SourceInstance");
            if (hasSource != hasSourceInstance || (hasSource && (!t.contains("SourcePos", Tag.TAG_LONG) || !t.hasUUID("SourceInstance"))))
                throw new IllegalArgumentException("invalid spend source");
            var plan = new HiveSpendJournal.Plan(t.getUUID("Tx"), t.getUUID("Hive"),
                    HiveSpendJournal.Action.valueOf(t.getString("Action")), t.getLong("Cost"),
                    hasPos ? t.getLong("TargetPos") : null, hasPos ? t.getUUID("TargetInstance") : null,
                    hasSource ? t.getLong("SourcePos") : null, hasSource ? t.getUUID("SourceInstance") : null);
            entries.add(new HiveSpendJournal.Entry(plan, HiveSpendJournal.State.valueOf(t.getString("State"))));
        }
        return HiveSpendJournal.restore(entries, ledger);
    }
}
