package com.carnis.mod.economy;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.world.level.saveddata.SavedData;
import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.UUID;

/** Persistence for inactive staging ownership registry, scoped by ServerLevel. */
public final class HiveOwnershipData extends SavedData {
    private static final int VERSION = 1;
    private HiveOwnership registry = new HiveOwnership();

    private String loadFailure;
    /** False means the parsed record is quarantined and must never be used or saved. */
    public boolean isHealthy() { return loadFailure == null; }
    public String loadFailure() { return loadFailure; }
    private void requireHealthy() {
        if (!isHealthy()) throw new IllegalStateException("quarantined economy data: " + loadFailure);
    }
    public static HiveOwnershipData load(CompoundTag root) {
        try { return loadChecked(root); }
        catch (RuntimeException invalid) {
            HiveOwnershipData quarantine = new HiveOwnershipData();
            quarantine.loadFailure = invalid.toString();
            return quarantine;
        }
    }
    private static HiveOwnershipData loadChecked(CompoundTag root) {
        if (!root.contains("Version", Tag.TAG_INT) || root.getInt("Version") != VERSION)
            throw new IllegalArgumentException("Unsupported or invalid ownership data version");
        ListTag hiveTags = checkedList(root, "Hives"), blockTags = checkedList(root, "Blocks"), entityTags = checkedList(root, "Entities");
        List<UUID> hives = new ArrayList<>();
        List<HiveOwnership.BlockBinding> blocks = new ArrayList<>();
        List<HiveOwnership.EntityBinding> entities = new ArrayList<>();
        for (int i = 0; i < hiveTags.size(); i++) hives.add(uuid(hiveTags.getCompound(i), "Hive"));
        for (int i = 0; i < blockTags.size(); i++) {
            CompoundTag tag = blockTags.getCompound(i);
            if (!tag.contains("Position", Tag.TAG_LONG)) throw new IllegalArgumentException("missing position");
            blocks.add(new HiveOwnership.BlockBinding(tag.getLong("Position"), uuid(tag, "Instance"),
                    uuid(tag, "Hive"), HiveOwnership.BlockKind.valueOf(string(tag, "Kind"))));
        }
        for (int i = 0; i < entityTags.size(); i++) {
            CompoundTag tag = entityTags.getCompound(i);
            entities.add(new HiveOwnership.EntityBinding(uuid(tag, "Entity"), uuid(tag, "Hive"),
                    HiveOwnership.EntityKind.valueOf(string(tag, "Kind"))));
        }
        HiveOwnershipData data = new HiveOwnershipData();
        data.registry = HiveOwnership.restore(new HiveOwnership.Snapshot(hives, blocks, entities));
        return data;
    }
    private static ListTag checkedList(CompoundTag root, String key) {
        if (!root.contains(key, Tag.TAG_LIST)) throw new IllegalArgumentException("missing list: " + key);
        ListTag list = root.getList(key, Tag.TAG_COMPOUND);
        if (!list.equals(root.get(key))) throw new IllegalArgumentException("invalid list: " + key);
        return list;
    }
    private static UUID uuid(CompoundTag tag, String key) {
        if (!tag.hasUUID(key)) throw new IllegalArgumentException("missing UUID: " + key);
        return tag.getUUID(key);
    }
    private static String string(CompoundTag tag, String key) {
        if (!tag.contains(key, Tag.TAG_STRING)) throw new IllegalArgumentException("missing string: " + key);
        return tag.getString(key);
    }
    @Override public CompoundTag save(CompoundTag root) {
        requireHealthy();
        HiveOwnership.Snapshot snapshot = registry.snapshot();
        root.putInt("Version", VERSION);
        ListTag hives = new ListTag();
        for (UUID hive : snapshot.hives()) { CompoundTag tag = new CompoundTag(); tag.putUUID("Hive", hive); hives.add(tag); }
        ListTag blocks = new ListTag();
        for (var binding : snapshot.blocks()) {
            CompoundTag tag = new CompoundTag(); tag.putLong("Position", binding.position());
            tag.putUUID("Instance", binding.instance()); tag.putUUID("Hive", binding.hive()); tag.putString("Kind", binding.kind().name());
            blocks.add(tag);
        }
        ListTag entities = new ListTag();
        for (var binding : snapshot.entities()) {
            CompoundTag tag = new CompoundTag(); tag.putUUID("Entity", binding.entity());
            tag.putUUID("Hive", binding.hive()); tag.putString("Kind", binding.kind().name()); entities.add(tag);
        }
        root.put("Hives", hives); root.put("Blocks", blocks); root.put("Entities", entities); return root;
    }
    public boolean createHive(UUID hive) { requireHealthy(); boolean v = registry.createHive(hive); if (v) setDirty(); return v; }
    public boolean hasHive(UUID hive) { requireHealthy(); return registry.hasHive(hive); }
    public List<Long> heartPositions(UUID hive) { requireHealthy(); return registry.heartPositions(hive); }
    public HiveOwnership.BlockBinding block(long pos) { requireHealthy(); return registry.block(pos); }
    public HiveOwnership.EntityBinding entity(UUID id) { requireHealthy(); return registry.entity(id); }
    public boolean bindBlock(long pos, UUID instance, UUID hive, HiveOwnership.BlockKind kind) {
        requireHealthy(); boolean v = registry.bindBlock(pos, instance, hive, kind); if (v) setDirty(); return v;
    }
    public boolean removeBlock(long pos, UUID expected) { requireHealthy(); boolean v = registry.removeBlock(pos, expected); if (v) setDirty(); return v; }
    public boolean bindEntity(UUID entity, UUID hive, HiveOwnership.EntityKind kind) {
        requireHealthy(); boolean v = registry.bindEntity(entity, hive, kind); if (v) setDirty(); return v;
    }
    public boolean removeEntity(UUID entity, UUID hive) { requireHealthy(); boolean v = registry.removeEntity(entity, hive); if (v) setDirty(); return v; }
    public HiveOwnership.Claim resolve(Collection<UUID> candidates, boolean complete) { requireHealthy(); return registry.resolve(candidates, complete); }
    public HiveOwnership.Snapshot snapshot() { requireHealthy(); return registry.snapshot(); }
    HiveOwnership registryForAggregate() { requireHealthy(); return registry; }
}
