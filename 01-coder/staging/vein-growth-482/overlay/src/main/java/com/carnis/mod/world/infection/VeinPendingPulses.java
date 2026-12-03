package com.carnis.mod.world.infection;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;

import java.util.ArrayDeque;
import java.util.Deque;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** Pulses stopped by an unloaded chunk. No chunk is loaded just to propagate. */
public final class VeinPendingPulses extends SavedData {
    private record Key(long pos, UUID id) { }
    public record Pulse(long delta, int remaining) { }
    private final Map<Key, Deque<Pulse>> pending = new HashMap<>();

    public static VeinPendingPulses get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(VeinPendingPulses::load, VeinPendingPulses::new, "carnis_vein_pulses");
    }
    public static VeinPendingPulses load(CompoundTag tag) {
        VeinPendingPulses data = new VeinPendingPulses();
        ListTag list = tag.getList("Pulses", Tag.TAG_COMPOUND);
        for (int i = 0; i < list.size(); i++) {
            CompoundTag entry = list.getCompound(i);
            if (!entry.hasUUID("Id")) continue;
            int remaining = entry.getInt("Remaining"); long delta = entry.getLong("Delta");
            if (remaining <= 0 || remaining > 24 || delta == 0 || delta == Long.MIN_VALUE) continue;
            data.pending.computeIfAbsent(new Key(entry.getLong("Pos"), entry.getUUID("Id")), ignored -> new ArrayDeque<>())
                    .addLast(new Pulse(delta, remaining));
        }
        return data;
    }
    @Override public CompoundTag save(CompoundTag tag) {
        ListTag list = new ListTag();
        pending.forEach((key, pulses) -> {
            for (Pulse pulse : pulses) {
                CompoundTag entry = new CompoundTag();
                entry.putLong("Pos", key.pos()); entry.putUUID("Id", key.id());
                entry.putLong("Delta", pulse.delta()); entry.putInt("Remaining", pulse.remaining()); list.add(entry);
            }
        });
        tag.put("Pulses", list); return tag;
    }
    public void enqueue(BlockPos pos, UUID id, long delta, int remaining) {
        pending.computeIfAbsent(new Key(pos.asLong(), id), ignored -> new ArrayDeque<>()).addLast(new Pulse(delta, remaining));
        setDirty();
    }
    public boolean hasPending(BlockPos pos, UUID id) {
        return pending.containsKey(new Key(pos.asLong(), id));
    }
    public Pulse poll(BlockPos pos, UUID id) {
        Key key = new Key(pos.asLong(), id); Deque<Pulse> pulses = pending.get(key);
        if (pulses == null) return null;
        Pulse pulse = pulses.pollFirst(); if (pulses.isEmpty()) pending.remove(key);
        setDirty(); return pulse;
    }
    public void discard(BlockPos pos, UUID id) {
        if (pending.remove(new Key(pos.asLong(), id)) != null) setDirty();
    }
}
