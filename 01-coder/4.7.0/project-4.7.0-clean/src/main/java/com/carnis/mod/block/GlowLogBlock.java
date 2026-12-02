package com.carnis.mod.block;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
public final class GlowLogBlock extends RotatedPillarBlock implements EntityBlock {
    public GlowLogBlock(Properties properties) { super(properties); }
    @Override public BlockEntity newBlockEntity(BlockPos pos, BlockState state) { return new com.carnis.mod.block.entity.HiveStructureBlockEntity(pos, state); }
}
