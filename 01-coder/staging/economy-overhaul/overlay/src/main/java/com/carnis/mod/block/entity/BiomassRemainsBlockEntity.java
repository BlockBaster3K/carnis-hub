package com.carnis.mod.block.entity;

import com.carnis.mod.economy.PreyClassifier;
import com.carnis.mod.economy.PreyYieldPolicy;
import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import java.util.UUID;

/** Provenance exists only when attached by the accepted-death remains handler. */
public final class BiomassRemainsBlockEntity extends BlockEntity {
    private UUID prey;
    private PreyYieldPolicy.Size size;
    public BiomassRemainsBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.BIOMASS_REMAINS.get(), pos, state);
    }
    public boolean markVictim(ServerLevel level, LivingEntity victim) {
        if (this.level != level || isRemoved() || prey != null || !level.hasChunkAt(worldPosition)
                || level.getBlockEntity(worldPosition) != this) return false;
        var assessment = PreyClassifier.classify(victim);
        if (assessment.size() == null) return false;
        prey = victim.getUUID(); size = assessment.size(); setChanged(); return true;
    }
    public UUID prey() { return prey; }
    public PreyYieldPolicy.Size preySize() { return size; }
    @Override protected void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag);
        if (prey != null && size != null) { tag.putUUID("CarnisPrey", prey); tag.putString("CarnisPreySize", size.name()); }
    }
    @Override public void load(CompoundTag tag) {
        super.load(tag); prey = null; size = null;
        if (!tag.hasUUID("CarnisPrey") || !tag.contains("CarnisPreySize", net.minecraft.nbt.Tag.TAG_STRING)) return;
        try { size = PreyYieldPolicy.Size.valueOf(tag.getString("CarnisPreySize")); prey = tag.getUUID("CarnisPrey"); }
        catch (IllegalArgumentException invalid) { prey = null; size = null; }
    }
}
