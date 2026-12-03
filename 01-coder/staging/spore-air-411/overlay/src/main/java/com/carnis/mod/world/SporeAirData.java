package com.carnis.mod.world;

import com.carnis.mod.block.entity.SporeBloomerBlockEntity;
import com.carnis.mod.block.entity.SporeSproutBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.chunk.LevelChunk;
import net.minecraft.world.level.saveddata.SavedData;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/** Persistent tenths of a percent per dimension/chunk; no chunks are force-loaded. */
public final class SporeAirData extends SavedData {
    private static final int MAX = 1000, TRANSFER = 50, WORK_BUDGET = 64;
    private static final int[] THRESHOLDS = {500, 750, 1000};
    private static final int[] NEIGHBOUR_MINIMUM = {250, 500, 750};
    private static final int[][] DIRECTIONS = {{1,0},{0,1},{-1,0},{0,-1}};
    private static final class Entry {
        int amount, rules;
        long pending;
    }
    private static final class Search {
        final long origin, revision;
        final ArrayDeque<Long> frontier = new ArrayDeque<>();
        final Set<Long> visited = new HashSet<>();
        Search(long origin, long revision) { this.origin = origin; this.revision = revision; frontier.add(origin); visited.add(origin); }
    }
    private final Map<Long, Entry> entries = new HashMap<>();
    private final ArrayList<Set<Long>> loadedBuckets = new ArrayList<>(120);
    private final ArrayDeque<Long> rules = new ArrayDeque<>(), outgoing = new ArrayDeque<>();
    private final Set<Long> queuedRules = new HashSet<>(), queuedOutgoing = new HashSet<>();
    private final Map<Long, Long> retryAfter = new HashMap<>();
    private Search search;
    // A suspended search must not follow a stale path after loading, unloading or saturation changes.
    private long connectivityRevision;

    public SporeAirData() { for (int i = 0; i < 120; i++) loadedBuckets.add(new HashSet<>()); }
    public static SporeAirData get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(SporeAirData::load, SporeAirData::new, "carnis_spore_air");
    }
    public static SporeAirData load(CompoundTag tag) {
        SporeAirData data = new SporeAirData();
        ListTag list = tag.getList("Chunks", Tag.TAG_COMPOUND);
        for (int i = 0; i < list.size(); i++) {
            CompoundTag value = list.getCompound(i); long key = value.getLong("Chunk");
            Entry e = new Entry(); e.amount = Math.max(0, Math.min(MAX, value.getInt("Air")));
            e.rules = value.getInt("Rules") & 7; e.pending = Math.max(0L, value.getLong("Pending"));
            if (e.amount == 0 && e.rules == 0 && e.pending == 0) continue;
            data.entries.put(key, e);
            if (e.rules != 0) data.queueRules(key);
            if (e.pending != 0) data.queueOutgoing(key);
        }
        return data;
    }
    @Override public CompoundTag save(CompoundTag tag) {
        ListTag list = new ListTag();
        entries.forEach((key, e) -> {
            CompoundTag value = new CompoundTag(); value.putLong("Chunk", key);
            value.putInt("Air", e.amount); value.putInt("Rules", e.rules); value.putLong("Pending", e.pending); list.add(value);
        });
        tag.put("Chunks", list); return tag;
    }
    private static long key(BlockPos pos) { return ChunkPos.asLong(pos.getX() >> 4, pos.getZ() >> 4); }
    private static long neighbour(long key, int dx, int dz) {
        return ChunkPos.asLong(ChunkPos.getX(key) + dx, ChunkPos.getZ(key) + dz);
    }
    private static int bucket(long key) { return Math.floorMod(Long.hashCode(key), 120); }
    private void watch(ServerLevel level, long key) {
        if (level.getChunkSource().getChunkNow(ChunkPos.getX(key), ChunkPos.getZ(key)) != null)
            loadedBuckets.get(bucket(key)).add(key);
    }
    public void chunkLoaded(long key) { connectivityRevision++; if (entries.containsKey(key)) loadedBuckets.get(bucket(key)).add(key); }
    public void chunkUnloaded(long key) { connectivityRevision++; loadedBuckets.get(bucket(key)).remove(key); }
    public int amount(BlockPos pos) { Entry e = entries.get(key(pos)); return e == null ? 0 : e.amount; }
    private void queueRules(long key) { if (queuedRules.add(key)) rules.addLast(key); }
    private void queueOutgoing(long key) {
        if ((search == null || search.origin != key) && queuedOutgoing.add(key)) outgoing.addLast(key);
    }
    private Entry entry(ServerLevel level, long key) {
        Entry e = entries.computeIfAbsent(key, ignored -> new Entry()); watch(level, key); return e;
    }
    /** Add to the local chunk; queue any excess instead of throwing it away. */
    private void add(ServerLevel level, long key, int amount) {
        if (amount <= 0) return;
        Entry e = entry(level, key); int before = e.amount;
        int accepted = Math.min(amount, MAX - before); e.amount += accepted;
        if (before < MAX && e.amount == MAX) connectivityRevision++;
        for (int i = 0; i < THRESHOLDS.length; i++) {
            if (before < THRESHOLDS[i] && e.amount >= THRESHOLDS[i]) e.rules |= 1 << i;
        }
        if (e.rules != 0) queueRules(key);
        int excess = amount - accepted;
        if (excess > 0) {
            e.pending = e.pending > Long.MAX_VALUE - excess ? Long.MAX_VALUE : e.pending + excess;
            queueOutgoing(key);
        }
        setDirty();
    }
    /** Values: 10 = one percent, 1 = one tenth of a percent. */
    public static void emit(ServerLevel level, BlockPos pos, int tenths) { get(level).add(level, key(pos), tenths); }
    private void runRules(ServerLevel level) {
        for (int work = 0; work < WORK_BUDGET && !rules.isEmpty(); work++) {
            long key = rules.removeFirst(); queuedRules.remove(key); Entry e = entries.get(key);
            if (e == null || e.rules == 0) continue;
            int index = Integer.numberOfTrailingZeros(e.rules);
            e.rules &= ~(1 << index); setDirty();
            if (e.amount >= THRESHOLDS[index]) {
                int rotation = Math.floorMod(Long.hashCode(key), 4);
                for (int i = 0; i < 4; i++) {
                    int[] dir = DIRECTIONS[(rotation + i) % 4]; long other = neighbour(key, dir[0], dir[1]);
                    Entry target = entries.get(other); int otherAmount = target == null ? 0 : target.amount;
                    if (otherAmount < NEIGHBOUR_MINIMUM[index]) {
                        if (e.amount == MAX) connectivityRevision++;
                        e.amount -= TRANSFER;
                        add(level, other, TRANSFER);
                    }
                }
            }
            if (e.rules != 0) queueRules(key);
        }
    }
    private void runOutgoing(ServerLevel level) {
        long now = level.getGameTime();
        if (search == null) {
            int candidates = Math.min(outgoing.size(), 16);
            while (candidates-- > 0 && search == null) {
                long origin = outgoing.removeFirst(); queuedOutgoing.remove(origin);
                Entry e = entries.get(origin);
                if (e == null || e.pending == 0) continue;
                if (e.rules != 0 || now < retryAfter.getOrDefault(origin, 0L)
                        || level.getChunkSource().getChunkNow(ChunkPos.getX(origin), ChunkPos.getZ(origin)) == null) {
                    queueOutgoing(origin); continue;
                }
                if (e.amount < MAX) {
                    LevelChunk chunk = level.getChunkSource().getChunkNow(ChunkPos.getX(origin), ChunkPos.getZ(origin));
                    if (!hasSource(chunk)) { retryAfter.put(origin, now + 120L); queueOutgoing(origin); continue; }
                    int moved = (int)Math.min(e.pending, Math.min(10L, (long)MAX - e.amount));
                    e.pending -= moved; add(level, origin, moved); setDirty();
                    if (e.pending > 0) queueOutgoing(origin);
                } else search = new Search(origin, connectivityRevision);
            }
        }
        if (search == null) return;
        Entry origin = entries.get(search.origin);
        if (origin == null || origin.pending == 0) { search = null; return; }
        if (search.revision != connectivityRevision || origin.rules != 0 || origin.amount < MAX
                || level.getChunkSource().getChunkNow(ChunkPos.getX(search.origin), ChunkPos.getZ(search.origin)) == null) {
            long from = search.origin; search = null; queueOutgoing(from); return;
        }
        for (int work = 0; work < WORK_BUDGET && !search.frontier.isEmpty(); work++) {
            long node = search.frontier.removeFirst();
            for (int[] direction : DIRECTIONS) {
                long next = neighbour(node, direction[0], direction[1]);
                if (!search.visited.add(next) || level.getChunkSource().getChunkNow(ChunkPos.getX(next), ChunkPos.getZ(next)) == null) continue;
                Entry target = entries.get(next); int value = target == null ? 0 : target.amount;
                if (value < MAX) {
                    int moved = (int)Math.min(origin.pending, Math.min(10L, (long)MAX - value));
                    origin.pending -= moved; long from = search.origin; search = null;
                    add(level, next, moved); setDirty();
                    if (origin.pending > 0) queueOutgoing(from);
                    return;
                }
                search.frontier.addLast(next);
            }
        }
        if (search.frontier.isEmpty()) {
            long from = search.origin; search = null; retryAfter.put(from, now + 120L); queueOutgoing(from);
        }
    }
    private static boolean hasSource(LevelChunk chunk) {
        return chunk != null && chunk.getBlockEntities().values().stream().anyMatch(be -> !be.isRemoved()
                && (be instanceof SporeBloomerBlockEntity || be instanceof SporeSproutBlockEntity));
    }
    private void decay(ServerLevel level, long key) {
        Entry e = entries.get(key);
        if (e == null) return;
        LevelChunk chunk = level.getChunkSource().getChunkNow(ChunkPos.getX(key), ChunkPos.getZ(key));
        if (chunk == null) { loadedBuckets.get(bucket(key)).remove(key); return; }
        if (!hasSource(chunk) && e.amount > 0) {
            if (e.amount == MAX) connectivityRevision++;
            e.amount = Math.max(0, e.amount - 5); setDirty();
        }
        if (e.amount == 0 && e.pending == 0 && e.rules == 0) {
            entries.remove(key); loadedBuckets.get(bucket(key)).remove(key); retryAfter.remove(key); setDirty();
        }
    }
    public void tick(ServerLevel level) {
        runRules(level);
        runOutgoing(level);
        int slot = Math.floorMod(level.getGameTime(), 120);
        for (long key : new ArrayList<>(loadedBuckets.get(slot))) decay(level, key);
    }
}
