package com.carnis.mod.economy;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import java.util.Objects;
import java.util.UUID;

/**
 * Persistent identity for a heart (owner + block instance) or entity (owner +
 * vanilla entity UUID). This does not register or migrate the object. Invalid
 * raw identity tags are retained and never silently converted to unbound.
 */
public final class HiveNodeIdentity {
    private static final String HIVE = "carnis:economy_hive";
    private static final String INSTANCE = "carnis:economy_instance";
    private final boolean block;
    private final boolean corrupt;
    private final Tag rawHive;
    private final Tag rawInstance;
    private UUID hive;
    private UUID instance;

    private HiveNodeIdentity(boolean block, UUID hive, UUID instance, boolean corrupt, Tag rawHive, Tag rawInstance) {
        this.block = block; this.hive = hive; this.instance = instance; this.corrupt = corrupt;
        this.rawHive = rawHive; this.rawInstance = rawInstance;
    }
    public static HiveNodeIdentity unboundBlock() { return new HiveNodeIdentity(true, null, null, false, null, null); }
    public static HiveNodeIdentity unboundEntity(UUID entity) {
        return new HiveNodeIdentity(false, null, Objects.requireNonNull(entity), false, null, null);
    }
    public static HiveNodeIdentity readBlock(CompoundTag tag) {
        Objects.requireNonNull(tag);
        Tag rawHive = tag.get(HIVE), rawInstance = tag.get(INSTANCE);
        if (rawHive == null && rawInstance == null) return unboundBlock();
        if (!tag.hasUUID(HIVE) || !tag.hasUUID(INSTANCE))
            return new HiveNodeIdentity(true, null, null, true, copy(rawHive), copy(rawInstance));
        return new HiveNodeIdentity(true, tag.getUUID(HIVE), tag.getUUID(INSTANCE), false, null, null);
    }
    public static HiveNodeIdentity readEntity(CompoundTag tag, UUID entity) {
        Objects.requireNonNull(tag); Objects.requireNonNull(entity);
        Tag rawHive = tag.get(HIVE);
        if (rawHive == null) return unboundEntity(entity);
        if (!tag.hasUUID(HIVE)) return new HiveNodeIdentity(false, null, entity, true, copy(rawHive), null);
        return new HiveNodeIdentity(false, tag.getUUID(HIVE), entity, false, null, null);
    }
    public boolean isValid() { return !corrupt; }
    public boolean isBound() { return !corrupt && hive != null; }
    public UUID hive() { return hive; }
    public UUID instance() { return instance; }
    /** Bind only once, or confirm exactly the same binding; never reassign. */
    public boolean bind(UUID expectedHive, UUID expectedInstance) {
        Objects.requireNonNull(expectedHive); Objects.requireNonNull(expectedInstance);
        if (corrupt) return false;
        if (hive != null) return hive.equals(expectedHive) && instance.equals(expectedInstance);
        if (!block && !instance.equals(expectedInstance)) return false;
        hive = expectedHive; instance = expectedInstance; return true;
    }
    public void write(CompoundTag tag) {
        Objects.requireNonNull(tag);
        if (corrupt) {
            if (rawHive != null) tag.put(HIVE, rawHive.copy());
            if (block && rawInstance != null) tag.put(INSTANCE, rawInstance.copy());
        } else if (hive != null) {
            tag.putUUID(HIVE, hive);
            if (block) tag.putUUID(INSTANCE, instance);
        }
    }
    private static Tag copy(Tag tag) { return tag == null ? null : tag.copy(); }
}
