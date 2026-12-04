package com.carnis.mod.block;

import com.carnis.mod.block.entity.SentinelBeaconBlockEntity;
import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.minecraft.world.level.BlockGetter;

import javax.annotation.Nullable;

/**
 * Дозорная Игла — улучшенный Страж: безмолвный импульс, бьющий враждебных
 * в радиусе конфига (по умолчанию 32 блока).
 */
public final class SentinelSpireBlock extends BaseEntityBlock {
    private static final VoxelShape SHAPE = Shapes.box(0.2D, 0.0D, 0.2D, 0.8D, 1.0D, 0.8D);

    public SentinelSpireBlock(BlockBehaviour.Properties properties) { super(properties); }

    @Override public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }

    @Override public RenderShape getRenderShape(BlockState state) { return RenderShape.ENTITYBLOCK_ANIMATED; }

    @Override public void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moving) {
        super.onPlace(state, level, pos, old, moving);
        if (!old.is(state.getBlock()) && level instanceof ServerLevel server)
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, true);
    }

    @Override public void onRemove(BlockState state, Level level, BlockPos pos, BlockState next, boolean moving) {
        if (!state.is(next.getBlock()) && level instanceof ServerLevel server) {
            com.carnis.mod.economy.SpireEconomy.removed(server, pos);
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, false);
        }
        if (level instanceof ServerLevel server) HiveMultipart.spireRemoved(server, pos, state, next);
        if (level instanceof net.minecraft.server.level.ServerLevel cooldownLevel)
            com.carnis.mod.world.OrganRecoveryCooldown.removed(cooldownLevel, pos, state, next);
        super.onRemove(state, level, pos, next, moving);
    }

    @Override public void randomTick(BlockState state, ServerLevel level, BlockPos pos, net.minecraft.util.RandomSource random) {
        com.carnis.mod.world.HiveNetwork.observe(level, pos, state, true);
    }

    @Override public void animateTick(BlockState state, Level level, BlockPos pos, net.minecraft.util.RandomSource random) {
        if (random.nextInt(10) == 0) {
            level.addParticle(ParticleTypes.ELECTRIC_SPARK,
                    pos.getX() + 0.3D + random.nextDouble() * 0.4D,
                    pos.getY() + random.nextDouble(),
                    pos.getZ() + 0.3D + random.nextDouble() * 0.4D, 0.0D, 0.015D, 0.0D);
        }
    }

    @Nullable
    @Override public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new SentinelBeaconBlockEntity(pos, state);
    }

    @Nullable
    @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(
            Level level, BlockState state, BlockEntityType<T> type) {
        if (level.isClientSide) return null;
        return createTickerHelper(type, ModBlockEntities.SENTINEL_SPIRE.get(), SentinelBeaconBlockEntity::serverTick);
    }
}
