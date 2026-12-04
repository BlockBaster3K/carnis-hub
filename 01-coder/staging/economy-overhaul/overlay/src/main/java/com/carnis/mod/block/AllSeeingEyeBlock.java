package com.carnis.mod.block;

import com.carnis.mod.block.entity.AllSeeingEyeBlockEntity;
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
 * Всевидящее Око — улучшенное Око Разума (в 3 раза больший радиус,
 * те же механики). Выращивается отпрыском на месте Ока.
 */
public final class AllSeeingEyeBlock extends BaseEntityBlock {
    private static final VoxelShape SHAPE = Shapes.box(0.15D, 0.0D, 0.15D, 0.85D, 1.0D, 0.85D);

    public AllSeeingEyeBlock(BlockBehaviour.Properties properties) { super(properties); }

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
        if (!state.is(next.getBlock()) && level instanceof ServerLevel server)
            { com.carnis.mod.world.HiveNetwork.observe(server, pos, state, false);
              com.carnis.mod.world.EyeRelayNetwork.get(server).removeEye(server, pos, false); }
        if (!state.is(next.getBlock()) && level instanceof net.minecraft.server.level.ServerLevel economicLevel)
            com.carnis.mod.economy.EyeEconomy.removed(economicLevel, pos);
        if (level instanceof net.minecraft.server.level.ServerLevel cooldownLevel)
            com.carnis.mod.world.OrganRecoveryCooldown.removed(cooldownLevel, pos, state, next);
        super.onRemove(state, level, pos, next, moving);
    }

    @Override public void randomTick(BlockState state, ServerLevel level, BlockPos pos, net.minecraft.util.RandomSource random) {
        com.carnis.mod.world.HiveNetwork.observe(level, pos, state, true);
    }

    @Override public void animateTick(BlockState state, Level level, BlockPos pos, net.minecraft.util.RandomSource random) {
        if (random.nextInt(6) != 0) return;
        level.addParticle(random.nextBoolean() ? ParticleTypes.GLOW : ParticleTypes.CRIMSON_SPORE,
                pos.getX() + 0.3D + random.nextDouble() * 0.4D,
                pos.getY() + 0.65D + random.nextDouble() * 0.3D,
                pos.getZ() + 0.3D + random.nextDouble() * 0.4D, 0.0D, 0.01D, 0.0D);
    }

    @Nullable
    @Override public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new AllSeeingEyeBlockEntity(pos, state);
    }

    @Nullable
    @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(
            Level level, BlockState state, BlockEntityType<T> type) {
        if (level.isClientSide) {
            return createTickerHelper(type, ModBlockEntities.ALL_SEEING_EYE.get(), AllSeeingEyeBlockEntity::clientTick);
        }
        return createTickerHelper(type, ModBlockEntities.ALL_SEEING_EYE.get(), AllSeeingEyeBlockEntity::serverTick);
    }
}
