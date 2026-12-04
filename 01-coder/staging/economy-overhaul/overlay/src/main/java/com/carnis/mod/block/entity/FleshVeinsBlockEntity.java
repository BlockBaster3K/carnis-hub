package com.carnis.mod.block.entity;

import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

import javax.annotation.Nullable;
import java.util.UUID;

/** Unticked glow marker with lineage for newly grown veins. */
public final class FleshVeinsBlockEntity extends BlockEntity {
    private com.carnis.mod.economy.HiveNodeIdentity economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.unboundBlock();
    public boolean economicIdentityValid() { return economicIdentity.isValid(); }
    public UUID economicHiveId() { return economicIdentity.hive(); }
    public UUID economicInstanceId() { return economicIdentity.instance(); }
    public boolean bindEconomicIdentity(UUID hive, UUID transaction) {
        if (!economicIdentity.bind(hive, transaction)) return false;
        setChanged(); return true;
    }
    private UUID identity;
    private BlockPos parentPos;
    private UUID parentIdentity;
    private boolean absorptionPending;

    public FleshVeinsBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.FLESH_VEINS.get(), pos, state);
    }
    public UUID identity() {
        if (identity == null) { identity = UUID.randomUUID(); setChanged(); }
        return identity;
    }
    @Nullable public BlockPos parentPos() { return parentPos; }
    @Nullable public UUID parentIdentity() { return parentIdentity; }
    public void setParent(BlockPos pos, UUID id) {
        parentPos = pos.immutable(); parentIdentity = id; setChanged();
    }
    public boolean absorptionPending() { return absorptionPending; }
    public void setAbsorptionPending(boolean pending) {
        if (absorptionPending != pending) { absorptionPending = pending; setChanged(); }
    }
    @Override protected void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag);
        economicIdentity.write(tag);
        if (identity != null) tag.putUUID("VeinIdentity", identity);
        if (parentPos != null && parentIdentity != null) {
            tag.putLong("VeinParentPos", parentPos.asLong()); tag.putUUID("VeinParentId", parentIdentity);
        }
        if (absorptionPending) tag.putBoolean("VeinAbsorptionPending", true);
    }
    @Override public void load(CompoundTag tag) {
        super.load(tag);
        economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.readBlock(tag);
        identity = tag.hasUUID("VeinIdentity") ? tag.getUUID("VeinIdentity") : null;
        parentPos = tag.contains("VeinParentPos") && tag.hasUUID("VeinParentId")
                ? BlockPos.of(tag.getLong("VeinParentPos")) : null;
        parentIdentity = parentPos == null ? null : tag.getUUID("VeinParentId");
        absorptionPending = tag.getBoolean("VeinAbsorptionPending");
    }
}
