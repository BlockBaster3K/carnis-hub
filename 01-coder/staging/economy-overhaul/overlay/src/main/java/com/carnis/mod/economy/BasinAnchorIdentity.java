package com.carnis.mod.economy;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import java.util.UUID;

/** Basin anchor identity codec; malformed records cannot become unbound on save. */
public final class BasinAnchorIdentity {
    private HiveNodeIdentity identity = HiveNodeIdentity.unboundBlock();
    private Long center;
    private boolean invalidCenter;
    public boolean isValid() { return identity.isValid() && !invalidCenter && (identity.hive() == null) == (center == null); }
    public UUID hive() { return identity.hive(); }
    public UUID instance() { return identity.instance(); }
    public Long center() { return center; }
    public boolean bind(UUID hive, UUID instance, long basin) {
        if (!isValid() || center != null && center.longValue() != basin) return false;
        if (!identity.bind(hive, instance)) return false;
        center = basin; return true;
    }
    public void write(CompoundTag tag) {
        identity.write(tag);
        if (center != null) tag.putLong("BasinCenter", center);
        // Preserve an invalid marker so a later save cannot silently repair corruption.
        if (invalidCenter) tag.putString("BasinCenterInvalid", "invalid");
    }
    public static BasinAnchorIdentity read(CompoundTag tag) {
        BasinAnchorIdentity result = new BasinAnchorIdentity();
        result.identity = HiveNodeIdentity.readBlock(tag);
        result.invalidCenter = tag.contains("BasinCenterInvalid")
                || (tag.contains("BasinCenter") && !tag.contains("BasinCenter", Tag.TAG_LONG));
        result.center = tag.contains("BasinCenter", Tag.TAG_LONG) ? tag.getLong("BasinCenter") : null;
        return result;
    }
}
