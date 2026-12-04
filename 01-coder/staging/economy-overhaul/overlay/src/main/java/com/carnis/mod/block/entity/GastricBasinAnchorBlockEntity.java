package com.carnis.mod.block.entity;

import com.carnis.mod.economy.BasinAnchorIdentity;
import com.carnis.mod.economy.BasinAssemblyProgress;
import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import java.util.UUID;

/** Identity of a single physical basin ring, stored in its east rim block. */
public final class GastricBasinAnchorBlockEntity extends BlockEntity {
    private BasinAnchorIdentity identity = new BasinAnchorIdentity();
    private BasinAssemblyProgress progress = new BasinAssemblyProgress();
    public GastricBasinAnchorBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.GASTRIC_BASIN_ANCHOR.get(), pos, state);
    }
    public boolean economicIdentityValid() { return identity.isValid(); }
    public UUID economicHiveId() { return identity.hive(); }
    public UUID economicInstanceId() { return identity.instance(); }
    public Long centerPosition() { return identity.center(); }
    public boolean bindEconomicIdentity(UUID hive, UUID instance, long basin) {
        if (!identity.bind(hive, instance, basin)) return false;
        setChanged(); return true;
    }
    public boolean assemblyValid() { return progress.isValid(); }
    public int preyCount() { return progress.preyCount(); }
    public int sacrificeTypeCount() { return progress.typeCount(); }
    public int notePrey() { int n = progress.notePrey(); if (n >= 0) setChanged(); return n; }
    public int noteSacrifice(String key) { int n = progress.noteType(key); if (n >= 0) setChanged(); return n; }
    public boolean resetAssembly() { boolean ok = progress.reset(); if (ok) setChanged(); return ok; }
    @Override protected void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag); identity.write(tag); tag.put("Assembly", progress.write());
    }
    @Override public void load(CompoundTag tag) {
        super.load(tag); identity = BasinAnchorIdentity.read(tag);
        progress = !tag.contains("Assembly") ? (identity.isValid() && identity.hive() == null
                    ? new BasinAssemblyProgress() : BasinAssemblyProgress.invalid())
                : tag.contains("Assembly", net.minecraft.nbt.Tag.TAG_COMPOUND)
                    ? BasinAssemblyProgress.read(tag.getCompound("Assembly")) : BasinAssemblyProgress.invalid();
    }
}
