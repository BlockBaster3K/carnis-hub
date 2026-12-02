package com.carnis.mod.block;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
public final class GlowLeavesBlock extends LeavesBlock implements EntityBlock {
    public GlowLeavesBlock(Properties properties) { super(properties); }
    @Override public BlockEntity newBlockEntity(BlockPos pos, BlockState state) { return new com.carnis.mod.block.entity.HiveStructureBlockEntity(pos, state); }
}
