package com.carnis.mod.block;

import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;

/** Основание и ствол Дозорной Иглы. */
public class SpireFleshBlock extends Block {
    public SpireFleshBlock(BlockBehaviour.Properties properties) { super(properties); }
    @Override public void onRemove(net.minecraft.world.level.block.state.BlockState state, net.minecraft.world.level.Level level,
            net.minecraft.core.BlockPos pos, net.minecraft.world.level.block.state.BlockState next, boolean moving) {
        if (level instanceof net.minecraft.server.level.ServerLevel server)
            HiveMultipart.spireRemoved(server, pos, state, next);
        super.onRemove(state, level, pos, next, moving);
    }
}
