package com.carnis.mod.block;

import com.carnis.mod.block.entity.AbyssalMawBlockEntity;
import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.pathfinder.BlockPathTypes;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

import javax.annotation.Nullable;

/**
 * Бездная Пасть — улучшенный Желудочный Бассейн (аналог омута возрождения
 * зергов из SC2): переваривает добычу быстрее, отдаёт сердцу больше
 * биомассы и сама рождает личинок отпрыска. Стоит в центре кислотного
 * бассейна; кольцо из кислотной плоти и источник желудочного сока
 * поднимаются вместе с пастью личинкой.
 */
public class AbyssalMawBlock extends net.minecraft.world.level.block.BaseEntityBlock {
    public AbyssalMawBlock(BlockBehaviour.Properties properties) { super(properties); }

    @Override public void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moving) {
        super.onPlace(state, level, pos, old, moving);
        if (!old.is(state.getBlock()) && level instanceof ServerLevel server)
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, true);
    }

    @Override public void onRemove(BlockState state, Level level, BlockPos pos, BlockState next, boolean moving) {
        if (!state.is(next.getBlock()) && level instanceof ServerLevel server)
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, false);
        if (!state.is(next.getBlock()) && level instanceof ServerLevel economicLevel)
            com.carnis.mod.economy.BasinEconomy.physicalRemoved(economicLevel, pos);
        if (level instanceof net.minecraft.server.level.ServerLevel cooldownLevel)
            com.carnis.mod.world.OrganRecoveryCooldown.removed(cooldownLevel, pos, state, next);
        super.onRemove(state, level, pos, next, moving);
    }

    @Override public void randomTick(BlockState state, ServerLevel level, BlockPos pos, net.minecraft.util.RandomSource random) {
        com.carnis.mod.world.HiveNetwork.observe(level, pos, state, true);
    }

    private static final VoxelShape OUTLINE_SHAPE = Shapes.block();
    private static final VoxelShape COLLISION_SHAPE = Shapes.box(0.0D, 0.0D, 0.0D, 1.0D, 0.25D, 1.0D);

    @Override public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return OUTLINE_SHAPE;
    }

    @Override public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return COLLISION_SHAPE;
    }

    @Nullable
    @Override public BlockPathTypes getBlockPathType(BlockState state, BlockGetter level, BlockPos pos, @Nullable net.minecraft.world.entity.Mob mob) {
        return BlockPathTypes.WALKABLE;
    }

    @Override public RenderShape getRenderShape(BlockState state) { return RenderShape.MODEL; }

    @Override public net.minecraft.world.level.block.entity.BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new AbyssalMawBlockEntity(pos, state);
    }

    @Nullable
    @Override public <T extends net.minecraft.world.level.block.entity.BlockEntity> net.minecraft.world.level.block.entity.BlockEntityTicker<T> getTicker(
            Level level, BlockState state, net.minecraft.world.level.block.entity.BlockEntityType<T> type) {
        if (level.isClientSide) {
            return createTickerHelper(type, ModBlockEntities.ABYSSAL_MAW.get(), AbyssalMawBlockEntity::clientTick);
        }
        return createTickerHelper(type, ModBlockEntities.ABYSSAL_MAW.get(), AbyssalMawBlockEntity::serverTick);
    }

    private static void digest(ServerLevel level, BlockPos pos) {
        if (level.getBlockEntity(pos) instanceof AbyssalMawBlockEntity maw) maw.markDigesting();
    }

    @Override
    public void entityInside(BlockState state, Level level, BlockPos pos, Entity entity) {
        super.entityInside(state, level, pos, entity);
        if (!(level instanceof ServerLevel server)) return;
        // Item stacks carry no prey receipt yet. Do not destroy them or credit the legacy dimension wallet.
        if (entity instanceof ItemEntity) return;
        if (entity instanceof LivingEntity living && living.tickCount % 20 == 0) {
            if (NeuralMossBlock.isHive(living) || !living.isAlive()) return;
            var heart = com.carnis.mod.world.DigestionSettlement.mark(server, pos, living);
            digest(server, pos);
            living.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1)); // II, сильнее бассейна
            living.hurt(server.damageSources().generic(), 1.5F);
            com.carnis.mod.world.DigestionSettlement.complete(server, living, heart, true);
            server.sendParticles(ParticleTypes.ITEM_SLIME, living.getX(), living.getY() + 0.1D, living.getZ(),
                    10, 0.2D, 0.1D, 0.2D, 0.02D);
            server.playSound(null, pos, com.carnis.mod.init.ModSounds.DIGESTOR_CHURN.get(), SoundSource.BLOCKS, 1.0F, 0.8F);
        }
    }
}
