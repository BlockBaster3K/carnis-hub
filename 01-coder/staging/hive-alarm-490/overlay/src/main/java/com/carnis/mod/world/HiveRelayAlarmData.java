package com.carnis.mod.world;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;

/** Per-eye spawn throttle in dimension data, so unloading the eye cannot reset it. */
public final class HiveRelayAlarmData extends SavedData {
    private final java.util.Map<Long, Long> nextSpawn = new java.util.HashMap<>();
    public static HiveRelayAlarmData get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(HiveRelayAlarmData::load, HiveRelayAlarmData::new, "carnis_relay_alarm");
    }
    public static HiveRelayAlarmData load(CompoundTag tag) {
        HiveRelayAlarmData data = new HiveRelayAlarmData();
        long[] positions = tag.getLongArray("Eyes"), times = tag.getLongArray("Times");
        for (int i = 0; i < Math.min(positions.length, times.length); i++) data.nextSpawn.put(positions[i], times[i]);
        return data;
    }
    @Override public CompoundTag save(CompoundTag tag) {
        long[] positions = new long[nextSpawn.size()], times = new long[nextSpawn.size()]; int i = 0;
        for (var entry : nextSpawn.entrySet()) { positions[i] = entry.getKey(); times[i++] = entry.getValue(); }
        tag.putLongArray("Eyes", positions); tag.putLongArray("Times", times); return tag;
    }
    public boolean ready(ServerLevel level, BlockPos eye) { return level.getGameTime() >= nextSpawn.getOrDefault(eye.asLong(), 0L); }
    public void used(ServerLevel level, BlockPos eye) {
        nextSpawn.entrySet().removeIf(e -> e.getValue() <= level.getGameTime());
        nextSpawn.put(eye.asLong(), level.getGameTime() + 300L); setDirty();
    }
}
