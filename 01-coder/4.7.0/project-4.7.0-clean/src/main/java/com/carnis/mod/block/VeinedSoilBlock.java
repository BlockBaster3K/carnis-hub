package com.carnis.mod.block;

import com.carnis.mod.world.HiveNetwork;
import com.carnis.mod.world.infection.VeinMutationEngine;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;

/** Buffer soil seeds veins, but remains eligible for reinfection itself. */
public final class VeinedSoilBlock extends Block implements net.minecraft.world.level.block.EntityBlock {
    @Override public net.minecraft.world.level.block.entity.BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new com.carnis.mod.block.entity.HiveStructureBlockEntity(pos, state);
    }
    public VeinedSoilBlock(BlockBehaviour.Properties properties) {
        super(properties);
    }

    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moving) {
        super.onPlace(state, level, pos, old, moving);
        if (!old.is(state.getBlock()) && level instanceof ServerLevel server) {
            HiveNetwork.observe(server, pos, state, true);
        }
    }

    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState next, boolean moving) {
        if (!state.is(next.getBlock()) && level instanceof ServerLevel server) {
            HiveNetwork.observe(server, pos, state, false);
        }
        super.onRemove(state, level, pos, next, moving);
    }

    @Override
    public void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        // Older worlds contain soil created before it was indexed. Register it
        // when it ticks, then use the same heart/shock/range gates as flesh.
        HiveNetwork.observe(level, pos, state, true);
        VeinMutationEngine.tickFlesh(level, pos, random);
    }
}
