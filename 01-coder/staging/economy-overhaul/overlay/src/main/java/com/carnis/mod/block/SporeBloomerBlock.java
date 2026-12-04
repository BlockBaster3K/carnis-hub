package com.carnis.mod.block;

import com.carnis.mod.block.entity.SporeBloomerBlockEntity;
import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

import javax.annotation.Nullable;

/**
 * Споровик — единый ГеккоЛиб-блок Спорового Исполина (ТЗ заказчика 2026-12-01).
 *
 * <p>Заменяет процедурную конструкцию из обычных блоков (полый ствол 2×2 +
 * чаша 5×5). Стоит на одном блоке; модель (60.1 воксела, жерло над вершиной)
 * рисуется блок-сущностью, свечение — слоем {@code OptionalGlowLayer}
 * (циан-маски художника, #00FFFF). Форма коллизии — только подошва
 * {@code 12×12×3} воксела. В Улье регистрируется как купол (анти-снайпер
 * морок и удушение обрабатывает {@code SporeCanopyEvents}).
 */
public final class SporeBloomerBlock extends BaseEntityBlock {
    /** Форма основания: подошва 12×12×3 воксела (корневая пластина геометрии). */
    private static final VoxelShape SHAPE = box(2.0D, 0.0D, 2.0D, 14.0D, 3.0D, 14.0D);

    public SporeBloomerBlock(BlockBehaviour.Properties properties) {
        super(properties);
    }

    @Override
    public RenderShape getRenderShape(BlockState state) {
        return RenderShape.ENTITYBLOCK_ANIMATED;
    }

    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }

    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }

    @Nullable
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new SporeBloomerBlockEntity(pos, state);
    }

    @Nullable
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(
            Level level,
            BlockState state,
            BlockEntityType<T> blockEntityType
    ) {
        if (level.isClientSide) return null;
        return createTickerHelper(blockEntityType, ModBlockEntities.SPORE_BLOOMER.get(),
                SporeBloomerBlockEntity::serverTick);
    }

    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moving) {
        super.onPlace(state, level, pos, old, moving);
        if (!old.is(state.getBlock()) && level instanceof ServerLevel server) {
            // Купол Спорового Исполина — встаёт на учёт индекса Улья (ПВО/удушение).
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, true);
        }
    }

    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState next, boolean moving) {
        if (!state.is(next.getBlock()) && level instanceof ServerLevel server) {
            com.carnis.mod.economy.BloomerEconomy.removed(server, pos);
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, false);
        }
        super.onRemove(state, level, pos, next, moving);
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, net.minecraft.util.RandomSource random) {
        if (random.nextInt(6) == 0) {
            // Тихий споровый дымок над жерлом между эрупциями.
            double ventY = pos.getY() + SporeBloomerBlockEntity.VENT_HEIGHT;
            level.addParticle(ParticleTypes.CRIMSON_SPORE,
                    pos.getX() + 0.35D + random.nextDouble() * 0.3D, ventY,
                    pos.getZ() + 0.35D + random.nextDouble() * 0.3D,
                    0.0D, 0.02D + random.nextDouble() * 0.02D, 0.0D);
        }
    }
}
