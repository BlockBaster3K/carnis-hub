package com.carnis.mod.block;

import com.carnis.mod.world.infection.VeinMutationEngine;
import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.pathfinder.BlockPathTypes;
import net.minecraft.world.level.pathfinder.PathComputationType;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

public final class FleshBlock extends BaseEntityBlock {
    @Override public void onPlace(net.minecraft.world.level.block.state.BlockState state, net.minecraft.world.level.Level level,
            net.minecraft.core.BlockPos pos, net.minecraft.world.level.block.state.BlockState old, boolean moving) {
        super.onPlace(state, level, pos, old, moving);
        if (!old.is(state.getBlock()) && level instanceof net.minecraft.server.level.ServerLevel server)
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, true);
    }
    @Override public void onRemove(net.minecraft.world.level.block.state.BlockState state, net.minecraft.world.level.Level level,
            net.minecraft.core.BlockPos pos, net.minecraft.world.level.block.state.BlockState next, boolean moving) {
        if (!state.is(next.getBlock()) && level instanceof net.minecraft.server.level.ServerLevel server)
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, false);
        super.onRemove(state, level, pos, next, moving);
    }
    public FleshBlock(BlockBehaviour.Properties properties) {
        super(properties);
    }

    /**
     * Рендер-шейп MODEL (фикс 3.18.1). {@code BaseEntityBlock} по умолчанию
     * отдаёт {@code RenderShape.INVISIBLE}, из-за чего обычный модель плоти
     * не рисовался вообще: переход, рисуемый блок-сущностью, был единственным
     * видимым. Ванильная модель обязана оставаться видимой; блок-сущность
     * {@link com.carnis.mod.block.entity.FleshTransitionBlockEntity} продолжает
     * рисовать переход поверх (она работает независимо от render shape).
     */
    @Override
    public net.minecraft.world.level.block.RenderShape getRenderShape(BlockState state) {
        return net.minecraft.world.level.block.RenderShape.MODEL;
    }

    /**
     * Блок плоти — EntityBlock: переход плоти (модель владельца 2026-11-23,
     * «состояние блока, не отдельный блок») рисует блок-сущность — см.
     * {@link com.carnis.mod.block.entity.FleshTransitionBlockEntity} и
     * {@code client/renderer/FleshTransitionRenderer}. Рендер вычисляется из
     * соседей каждый кадр; тикать и синхронизировать ничего не нужно.
     */
    @Override
    public net.minecraft.world.level.block.entity.BlockEntity newBlockEntity(
            net.minecraft.core.BlockPos pos, net.minecraft.world.level.block.state.BlockState state) {
        return new com.carnis.mod.block.entity.FleshTransitionBlockEntity(pos, state);
    }

    /**
     * Свои мобы проходят сквозь плоть (задача N4).
     *
     * <p>Решение и его обоснование — в {@link HiveBody}: контекст несёт
     * сущность только у физики, поэтому и проверка стоит здесь. Игрок и
     * ванильные мобы видят обычную коллизию — сущности без namespace
     * {@code carnis} отсекаются.
     */
    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos,
                                        CollisionContext context) {
        return HiveBody.collisionFor(state, level, pos, context,
                super.getCollisionShape(state, level, pos, context));
    }

    /**
     * Проходимость для поиска пути.
     *
     * <p>Здесь нет контекста сущности, поэтому флаг общий — см. пояснение в
     * {@link HiveBody#pathfindable}. Без этого своего моба поиск пути всё
     * равно считал бы плоть стеной и путь сквозь неё не строился бы.
     */
    @Override
    public boolean isPathfindable(BlockState state, BlockGetter level, BlockPos pos,
                                  PathComputationType type) {
        return HiveBody.pathfindable(state, level, pos, type);
    }

    /**
     * Тип клетки для поиска пути (3.18.4): своим мобам — проходной
     * узел, остальным — стена. Иначе маршрут добычи и зверей вёл
     * СКВОЗЬ плоть в клетки, встать на которые нельзя, — мобы упирались
     * в стену и крутились (добыча не доходила до бассейна улья).
     */
    @Override
    public BlockPathTypes getBlockPathType(BlockState state, BlockGetter level, BlockPos pos,
                                           @javax.annotation.Nullable net.minecraft.world.entity.Mob mob) {
        return HiveBody.pathTypeFor(mob);
    }

    /**
     * Горит, как доски, — живая и окремневшая плоть (решение заказчика
     * 2026-11-28). Огнеупорная и обгоревшая не горят; мембрана в это решение
     * не входила и остаётся как была.
     */
    @Override
    public boolean isFlammable(BlockState state, BlockGetter level, BlockPos pos, Direction face) {
        return isBurningFlesh(state);
    }

    @Override
    public int getFireSpreadSpeed(BlockState state, BlockGetter level, BlockPos pos, Direction face) {
        return isBurningFlesh(state) ? 30 : 0;
    }

    @Override
    public int getFlammability(BlockState state, BlockGetter level, BlockPos pos, Direction face) {
        return isBurningFlesh(state) ? 60 : 0;
    }

    private static boolean isBurningFlesh(BlockState state) {
        return state.is(ModBlocks.LIVING_FLESH.get()) || state.is(ModBlocks.OSSIFIED_FLESH.get());
    }

    @Override
    public void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        com.carnis.mod.world.HiveNetwork.observe(level, pos, state, true);
        if ((state.is(ModBlocks.LIVING_FLESH.get()) || state.is(ModBlocks.OSSIFIED_FLESH.get()))
                && FleshIncineration.exposedToFireOrLava(level, pos)
                && random.nextFloat() < FleshIncineration.igniteChance(level)) {
            FleshIncineration.burn(level, pos, state);
            return;
        }
        float floraChance = CarnisConfig.SERVER.floraChancePercent.get().floatValue() / 100.0F;
        if (state.is(ModBlocks.LIVING_FLESH.get()) && random.nextFloat() < floraChance) {
            BlockPos above = pos.above();
            // No free unbound bulb/organ output from owned or uncertain flesh.
            if (com.carnis.mod.economy.FloraGrowthFence.legacyAllowed(level, pos, above)) {
                int floraCap = CarnisConfig.SERVER.floraLocalCap.get();
                if (countNearbyFlora(level, above, floraCap) < floraCap
                        && !com.carnis.mod.block.FloraSpacing.floraNearby(level, above)) {
                    // Веса: споровый росток 4, скопление пустул 4, нервный мох 3,
                    // мясная луковица 1 — луковица самая редкая из флоры (решение заказчика 2026-11-29).
                    int roll = random.nextInt(12);
                    BlockState plant;
                    if (roll < 4) {
                        plant = ModBlocks.SPORE_SPROUT.get().defaultBlockState();
                    } else if (roll < 8) {
                        plant = ModBlocks.PUSTULE_CLUSTER.get().defaultBlockState();
                    } else if (roll < 11) {
                        plant = ModBlocks.NEURAL_MOSS.get().defaultBlockState();
                    } else {
                        plant = ModBlocks.FLESH_BULB.get().defaultBlockState()
                                .setValue(com.carnis.mod.block.FleshBulbBlock.HANGING, false);
                    }
                    if (plant.canSurvive(level, above)
                            && com.carnis.mod.economy.FloraGrowthFence.legacyAllowed(level, pos, above))
                        level.setBlockAndUpdate(above, plant);
                }
            } else if (com.carnis.mod.economy.SeedFleshEconomy.owner(level, pos) != null
                    && level.isInWorldBounds(above) && level.hasChunkAt(above)
                    && level.getBlockState(above).isAir() && level.getBlockEntity(above) == null) {
                int floraCap = CarnisConfig.SERVER.floraLocalCap.get();
                if (countNearbyFlora(level, above, floraCap) < floraCap
                        && !com.carnis.mod.block.FloraSpacing.floraNearby(level, above)
                        && random.nextInt(12) == 11) {
                    BlockState bulb = ModBlocks.FLESH_BULB.get().defaultBlockState()
                            .setValue(com.carnis.mod.block.FleshBulbBlock.HANGING, false);
                    com.carnis.mod.economy.BulbGrowthEconomy.grow(level, pos, above, bulb,
                            () -> countNearbyFlora(level, above, floraCap) < floraCap
                                    && !com.carnis.mod.block.FloraSpacing.floraNearby(level, above));
                }
            }
        }
        if (state.is(ModBlocks.LIVING_FLESH.get())) VeinMutationEngine.tickFlesh(level, pos, random);
        if (state.is(ModBlocks.LIVING_FLESH.get()))
            com.carnis.mod.world.infection.FleshFeeding.feedFromFlesh(level, pos, random);
        if (state.is(ModBlocks.LIVING_FLESH.get()) && random.nextInt(12) == 0)
            com.carnis.mod.ecology.MaggotForaging.onFleshRandomTick(level, pos);
    }

    private static int countNearbyFlora(ServerLevel level, BlockPos center, int stopAt) {
        int count = 0;
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        for (int dx = -3; dx <= 3; dx++) {
            for (int dy = -3; dy <= 3; dy++) {
                for (int dz = -3; dz <= 3; dz++) {
                    cursor.setWithOffset(center, dx, dy, dz);
                    if (level.isOutsideBuildHeight(cursor) || !level.hasChunkAt(cursor)) continue;
                    BlockState nearby = level.getBlockState(cursor);
                    if (nearby.is(ModBlocks.SPORE_SPROUT.get())
                            || nearby.is(ModBlocks.PUSTULE_CLUSTER.get())
                            || nearby.is(ModBlocks.NEURAL_MOSS.get())
                            || nearby.is(ModBlocks.FLESH_BULB.get())) {
                        count++;
                        if (count >= stopAt) return count;
                    }
                }
            }
        }
        return count;
    }

}
