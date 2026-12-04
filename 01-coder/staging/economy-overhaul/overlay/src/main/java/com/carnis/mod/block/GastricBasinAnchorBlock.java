package com.carnis.mod.block;

import com.carnis.mod.block.entity.GastricBasinAnchorBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import javax.annotation.Nullable;

/** Full, solid rim cell; its model intentionally matches the surrounding acid flesh. */
public final class GastricBasinAnchorBlock extends BaseEntityBlock {
    public GastricBasinAnchorBlock(BlockBehaviour.Properties properties) { super(properties); }
    @Override public RenderShape getRenderShape(BlockState state) { return RenderShape.MODEL; }
    @Nullable @Override public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new GastricBasinAnchorBlockEntity(pos, state);
    }
    @Override public void onRemove(BlockState state, Level level, BlockPos pos, BlockState next, boolean moving) {
        if (!state.is(next.getBlock()) && level instanceof ServerLevel server)
            com.carnis.mod.economy.BasinEconomy.fluidAnchorRemoved(server, pos);
        super.onRemove(state, level, pos, next, moving);
    }
}
