package com.carnis.mod.block;

import com.carnis.mod.block.entity.ThornWhipBlockEntity;
import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraft.world.level.BlockGetter;

import javax.annotation.Nullable;

/**
 * Шипастая Плета — живой хлыст улья: бьёт враждебных мобов в радиусе
 * конфига (по умолчанию 4 блока) уроном и отбросом. Ставит наконечник
 * над собой при посадке.
 */
public final class ThornWhipBlock extends BaseEntityBlock {
    private static final VoxelShape SHAPE = Shapes.box(0.3D, 0.0D, 0.3D, 0.7D, 1.0D, 0.7D);

    public ThornWhipBlock(net.minecraft.world.level.block.state.BlockBehaviour.Properties properties) { super(properties); }

    @Override public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }

    @Override public RenderShape getRenderShape(BlockState state) { return RenderShape.ENTITYBLOCK_ANIMATED; }

    @Override public void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moving) {
        super.onPlace(state, level, pos, old, moving);
        if (old.is(state.getBlock())) return;
        if (level instanceof ServerLevel server) {
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, true);
            if (!com.carnis.mod.economy.VerticalBuildFence.whipTipSuppressed(server,pos)
                    && com.carnis.mod.economy.VerticalBuildFence.legacyWhipTipAllowed(server,pos)) {
                server.setBlockAndUpdate(pos.above(), com.carnis.mod.init.ModBlocks.THORN_WHIP_TIP.get().defaultBlockState());
            }
        }
    }

    @Override public void onRemove(BlockState state, Level level, BlockPos pos, BlockState next, boolean moving) {
        if (!state.is(next.getBlock()) && level instanceof ServerLevel server) {
            com.carnis.mod.economy.WhipEconomy.removed(server, pos);
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, false);
        }
        if (level instanceof ServerLevel server) HiveMultipart.whipRemoved(server, pos, state, next);
        super.onRemove(state, level, pos, next, moving);
    }

    @Override public void randomTick(BlockState state, ServerLevel level, BlockPos pos, net.minecraft.util.RandomSource random) {
        com.carnis.mod.world.HiveNetwork.observe(level, pos, state, true);
    }

    @Override public void animateTick(BlockState state, Level level, BlockPos pos, net.minecraft.util.RandomSource random) {
        if (random.nextInt(8) == 0) {
            level.addParticle(com.carnis.mod.init.ModParticles.BIOMASS_SPARK.get(),
                    pos.getX() + 0.5D, pos.getY() + random.nextDouble(), pos.getZ() + 0.5D,
                    0.0D, 0.01D, 0.0D);
        }
    }

    @Nullable
    @Override public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new ThornWhipBlockEntity(pos, state);
    }

    @Nullable
    @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(
            Level level, BlockState state, BlockEntityType<T> type) {
        if (level.isClientSide) return null;
        return createTickerHelper(type, ModBlockEntities.THORN_WHIP.get(), ThornWhipBlockEntity::serverTick);
    }
}
