package com.carnis.mod.world.infection;

import com.carnis.mod.block.entity.FleshVeinsBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;

import javax.annotation.Nullable;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** Persistent lineage index and at most three deferred cut impulses per vein. */
public final class VeinPendingPulses extends SavedData {
    public record Link(BlockPos pos, UUID id) { }
    private record Key(long pos, UUID id) { }
    private record Node(@Nullable Link parent) { }
    private final Map<Key, Node> nodes = new HashMap<>();
    private final Map<Key, Integer> cuts = new HashMap<>();
    private static Key key(BlockPos pos, UUID id) { return new Key(pos.asLong(), id); }
    public static VeinPendingPulses get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(VeinPendingPulses::load, VeinPendingPulses::new, "carnis_vein_pulses");
    }
    public static VeinPendingPulses load(CompoundTag tag) {
        VeinPendingPulses result = new VeinPendingPulses();
        ListTag list = tag.getList("Nodes", Tag.TAG_COMPOUND);
        for (int i = 0; i < list.size(); i++) {
            CompoundTag entry = list.getCompound(i);
            if (!entry.hasUUID("Id")) continue;
            Key key = new Key(entry.getLong("Pos"), entry.getUUID("Id"));
            Link parent = entry.contains("ParentPos") && entry.hasUUID("ParentId")
                    ? new Link(BlockPos.of(entry.getLong("ParentPos")), entry.getUUID("ParentId")) : null;
            result.nodes.put(key, new Node(parent));
            int count = entry.getInt("Cuts");
            if (count > 0) result.cuts.put(key, Math.min(3, count));
        }
        return result;
    }
    @Override public CompoundTag save(CompoundTag tag) {
        ListTag list = new ListTag();
        nodes.forEach((key, node) -> {
            CompoundTag entry = new CompoundTag(); entry.putLong("Pos", key.pos()); entry.putUUID("Id", key.id());
            if (node.parent() != null) {
                entry.putLong("ParentPos", node.parent().pos().asLong()); entry.putUUID("ParentId", node.parent().id());
            }
            entry.putInt("Cuts", cuts.getOrDefault(key, 0)); list.add(entry);
        });
        tag.put("Nodes", list); return tag;
    }
    /** The BlockEntity is authoritative when this chunk is loaded. */
    public void remember(FleshVeinsBlockEntity vein) {
        Key key = key(vein.getBlockPos(), vein.identity());
        BlockPos here = vein.getBlockPos(), p = vein.parentPos();
        boolean valid = p != null && vein.parentIdentity() != null && !p.equals(here)
                && Math.abs(p.getX() - here.getX()) <= 2 && Math.abs(p.getY() - here.getY()) <= 2
                && Math.abs(p.getZ() - here.getZ()) <= 2;
        Link parent = valid ? new Link(p, vein.parentIdentity()) : null;
        Node node = new Node(parent);
        if (!node.equals(nodes.get(key))) { nodes.put(key, node); setDirty(); }
    }
    public boolean contains(Link link) { return nodes.containsKey(key(link.pos(), link.id())); }
    @Nullable public Link parent(Link link) {
        Node node = nodes.get(key(link.pos(), link.id())); return node == null ? null : node.parent();
    }
    public void forget(BlockPos pos, UUID id) {
        Key key = key(pos, id); boolean changed = nodes.remove(key) != null;
        changed |= cuts.remove(key) != null;
        if (changed) setDirty();
    }
    public void enqueue(Link link, int count) {
        Key key = key(link.pos(), link.id());
        if (!nodes.containsKey(key) || count <= 0) return;
        int old = cuts.getOrDefault(key, 0), next = Math.min(3, old + Math.min(3, count));
        if (next != old) { cuts.put(key, next); setDirty(); }
    }
    public boolean hasPending(BlockPos pos, UUID id) { return cuts.containsKey(key(pos, id)); }
    public int take(BlockPos pos, UUID id) {
        Integer count = cuts.remove(key(pos, id));
        if (count == null) return 0;
        setDirty(); return count;
    }
}
