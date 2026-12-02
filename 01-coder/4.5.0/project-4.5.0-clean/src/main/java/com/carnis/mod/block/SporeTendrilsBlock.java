package com.carnis.mod.block;

import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.GrowingPlantHeadBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Споровые жгуты (ТЗ «ИИ мутации личинок и архитектурные структуры», 2026-11-30) —
 * {@code spore_tendrils}.
 *
 * <p>Свисающая флора Улья по образцу weeping vines: голова растёт ВНИЗ от
 * потолка плоти, при удлинении превращается в сегмент ({@link SporeTendrilsPlantBlock}),
 * а на её месте остаётся свежая голова со сброшенным {@code AGE}. Костная мука
 * удлиняет жгут на 1–3 блока.
 *
 * <p>Крепится только к живой/оссифицированной/огнеупорной плоти
 * ({@link #canAttachTo}); без точки опоры голова отваливается ванильным
 * запланированным тиком ({@code GrowingPlantBlock.tick}). Мировой генерации
 * и заспавна блок не получает (решение Директора 2026-11-30).
 *
 * <p>Свойство {@code age} — ванильное {@code AGE_25}; рендер потребляет
 * альфа-канал модели (cutout) как у ванильных растений.
 */
public class SporeTendrilsBlock extends GrowingPlantHeadBlock implements net.minecraft.world.level.block.EntityBlock {
    private static final VoxelShape SHAPE = Block.box(4.0D, 0.0D, 4.0D, 12.0D, 16.0D, 12.0D);
    /** Шанс ростка за случайный тик (как у weeping vines). */
    private static final double GROW_PROBABILITY = 0.15D;

    public SporeTendrilsBlock(BlockBehaviour.Properties properties) {
        super(properties, Direction.DOWN, SHAPE, false, GROW_PROBABILITY);
        this.registerDefaultState(this.stateDefinition.any().setValue(AGE, 0));
    }

    @javax.annotation.Nullable
    @Override
    public net.minecraft.world.level.block.entity.BlockEntity newBlockEntity(
            net.minecraft.core.BlockPos pos, net.minecraft.world.level.block.state.BlockState state) {
        return new com.carnis.mod.block.entity.HiveStructureBlockEntity(pos, state);
    }

    @Override
    protected int getBlocksToGrowWhenBonemealed(RandomSource random) {
        return random.nextIntBetweenInclusive(1, 3);
    }

    @Override
    protected boolean canGrowInto(BlockState state) {
        return state.isAir() || state.canBeReplaced();
    }

    @Override
    protected Block getBodyBlock() {
        return ModBlocks.SPORE_TENDRILS_PLANT.get();
    }

    @Override
    protected boolean canAttachTo(BlockState state) {
        return state.is(ModBlocks.LIVING_FLESH.get())
                || state.is(ModBlocks.OSSIFIED_FLESH.get())
                || state.is(ModBlocks.FIREPROOF_FLESH.get())
                || state.is(ModBlocks.FLESH_BULB.get());
    }
}
