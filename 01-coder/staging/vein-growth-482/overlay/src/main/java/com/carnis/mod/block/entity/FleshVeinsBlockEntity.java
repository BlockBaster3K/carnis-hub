package com.carnis.mod.block.entity;

import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

import javax.annotation.Nullable;
import java.util.UUID;

/** Unticked glow marker and persistent ancestry for veins grown by the hive. */
public final class FleshVeinsBlockEntity extends BlockEntity {
    private UUID identity;
    private BlockPos parentPos;
    private UUID parentIdentity;
    private long descendants;

    public FleshVeinsBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.FLESH_VEINS.get(), pos, state);
    }

    public UUID identity() {
        if (identity == null) { identity = UUID.randomUUID(); setChanged(); }
        return identity;
    }
    @Nullable public BlockPos parentPos() { return parentPos; }
    @Nullable public UUID parentIdentity() { return parentIdentity; }
    public long descendants() { return descendants; }
    public void setParent(@Nullable BlockPos pos, @Nullable UUID id) {
        parentPos = pos == null ? null : pos.immutable();
        parentIdentity = id;
        setChanged();
    }
    public void addDescendants(long delta) {
        if (delta > 0 && descendants > Long.MAX_VALUE - delta) descendants = Long.MAX_VALUE;
        else descendants = Math.max(0L, descendants + delta);
        setChanged();
    }
    @Override
    protected void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag);
        if (identity != null) tag.putUUID("VeinIdentity", identity);
        if (parentPos != null && parentIdentity != null) {
            tag.putLong("VeinParentPos", parentPos.asLong());
            tag.putUUID("VeinParentId", parentIdentity);
        }
        tag.putLong("VeinDescendants", descendants);
    }
    @Override
    public void load(CompoundTag tag) {
        super.load(tag);
        identity = tag.hasUUID("VeinIdentity") ? tag.getUUID("VeinIdentity") : null;
        parentPos = tag.contains("VeinParentPos") && tag.hasUUID("VeinParentId")
                ? BlockPos.of(tag.getLong("VeinParentPos")) : null;
        parentIdentity = parentPos == null ? null : tag.getUUID("VeinParentId");
        descendants = Math.max(0L, tag.getLong("VeinDescendants"));
    }
}
