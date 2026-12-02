package com.carnis.mod.block.entity;

import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/** Unticked marker for the fullbright vein pass; all appearance lives in the block state. */
public final class FleshVeinsBlockEntity extends BlockEntity {
    public FleshVeinsBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.FLESH_VEINS.get(), pos, state);
    }
}
