package com.carnis.mod.block;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraft.world.level.BlockGetter;

/** Наконечник Шипастой Плеты. Исчезает вместе с основанием. */
public final class ThornWhipTipBlock extends Block {
    private static final VoxelShape SHAPE = Shapes.box(0.22D, 0.35D, 0.22D, 0.78D, 1.0D, 0.78D);

    public ThornWhipTipBlock(BlockBehaviour.Properties properties) { super(properties); }

    @Override public net.minecraft.world.level.block.RenderShape getRenderShape(BlockState state) {
        return net.minecraft.world.level.block.RenderShape.INVISIBLE;
    }

    @Override public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }

    @Override public void neighborChanged(BlockState state, Level level, BlockPos pos, Block block, BlockPos from, boolean moving) {
        BlockPos base = pos.below();
        if (!level.getBlockState(base).is(com.carnis.mod.init.ModBlocks.THORN_WHIP.get())) {
            level.destroyBlock(pos, false);
        }
    }
}
