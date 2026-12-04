package com.carnis.mod.block;

import com.carnis.mod.block.entity.NerveDomeCoreBlockEntity;
import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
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
 * Сердце Нервного Купола — улучшенный Нервный Столп. При установке
 * (игроком или отпрыском) поднимает вокруг себя панцирь из четырёх плит.
 */
public final class NerveDomeCoreBlock extends BaseEntityBlock {
    private static final VoxelShape SHAPE = Shapes.box(0.06D, 0.0D, 0.06D, 0.94D, 0.75D, 0.94D);

    public NerveDomeCoreBlock(BlockBehaviour.Properties properties) { super(properties); }

    @Override public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPE;
    }

    @Override public RenderShape getRenderShape(BlockState state) { return RenderShape.ENTITYBLOCK_ANIMATED; }

    @Override public void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moving) {
        super.onPlace(state, level, pos, old, moving);
        if (old.is(state.getBlock())) return;
        if (level instanceof ServerLevel server) {
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, true);
            // Paid upgrades place each shell explicitly under their journal ticket.
            if (!com.carnis.mod.economy.DomeShellFence.autoSuppressed(server, pos)) buildShellRing(server, pos);
        }
    }

    /** Кольцо панциря: диагональные клетки того же уровня — пусто или плотяные
     *  жилы: жилы «заменяются» панцирем (заказчик 2026-11-30). */
    public static void buildShellRing(ServerLevel server, BlockPos pos) {
        for (int dx : new int[]{-1, 1}) {
            for (int dz : new int[]{-1, 1}) {
                // A previous placement may synchronously remove this core.
                if (!server.hasChunkAt(pos) || !server.getBlockState(pos).is(com.carnis.mod.init.ModBlocks.NERVE_DOME_CORE.get())) return;
                BlockPos shell = pos.offset(dx, 0, dz);
                if (com.carnis.mod.economy.DomeShellFence.legacyAllowed(server, shell)) {
                    server.setBlockAndUpdate(shell, com.carnis.mod.init.ModBlocks.NERVE_DOME_SHELL.get().defaultBlockState());
                }
            }
        }
    }

    @Override public void onRemove(BlockState state, Level level, BlockPos pos, BlockState next, boolean moving) {
        boolean despawn = !state.is(next.getBlock());
        if (despawn && level instanceof ServerLevel economicLevel)
            com.carnis.mod.economy.DomeEconomy.removed(economicLevel, pos);
        if (level instanceof net.minecraft.server.level.ServerLevel cooldownLevel)
            com.carnis.mod.world.OrganRecoveryCooldown.removed(cooldownLevel, pos, state, next);
        super.onRemove(state, level, pos, next, moving);
        if (despawn && level instanceof ServerLevel server) {
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, false);
            // Do not take a shell which is also adjacent to another core.
            HiveMultipart.domeCoreRemoved(server, pos);
        }
    }

    @Override public void randomTick(BlockState state, ServerLevel level, BlockPos pos, net.minecraft.util.RandomSource random) {
        com.carnis.mod.world.HiveNetwork.observe(level, pos, state, true);
    }

    @Override public void animateTick(BlockState state, Level level, BlockPos pos, net.minecraft.util.RandomSource random) {
        if (random.nextInt(7) == 0) {
            for (int i = 0; i < 3; i++) {
                double dx = (random.nextDouble() - 0.5D) * 0.5D;
                double dz = (random.nextDouble() - 0.5D) * 0.5D;
                level.addParticle(ParticleTypes.ELECTRIC_SPARK,
                        pos.getX() + 0.5D + dx * 0.3D, pos.getY() + 0.75D, pos.getZ() + 0.5D + dz * 0.3D,
                        dx * 0.25D, 0.08D + random.nextDouble() * 0.15D, dz * 0.25D);
            }
        }
    }

    @Nullable
    @Override public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new NerveDomeCoreBlockEntity(pos, state);
    }

    @Nullable
    @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(
            Level level, BlockState state, BlockEntityType<T> type) {
        if (level.isClientSide) return null;
        return createTickerHelper(type, ModBlockEntities.NERVE_DOME_CORE.get(), NerveDomeCoreBlockEntity::serverTick);
    }
}
