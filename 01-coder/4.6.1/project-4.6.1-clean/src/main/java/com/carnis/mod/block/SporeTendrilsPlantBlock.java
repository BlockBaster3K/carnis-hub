package com.carnis.mod.block;

import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.GrowingPlantBodyBlock;
import net.minecraft.world.level.block.GrowingPlantHeadBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * Промежуточный сегмент споровых жгутов (ТЗ 2026-11-30) — {@code spore_tendrils_plant}.
 *
 * <p>Второй член пары ванильного паттерна «растущий стебель»: голова
 * ({@link SporeTendrilsBlock}) висит вниз и при удлинении превращается в сегмент;
 * когда над нижним сегментом появляется свежая голова (или тело потеряло опору),
 * работает ванильная замена голова ⇄ тело. Индекс Улья сегменту не нужен —
 * это флора, а не структура. Мировая генерация и заспавн — вне ТЗ.
 */
public class SporeTendrilsPlantBlock extends GrowingPlantBodyBlock implements net.minecraft.world.level.block.EntityBlock {
    private static final VoxelShape SHAPE = Block.box(4.0D, 0.0D, 4.0D, 12.0D, 16.0D, 12.0D);

    public SporeTendrilsPlantBlock(BlockBehaviour.Properties properties) {
        super(properties, Direction.DOWN, SHAPE, false);
    }

    @javax.annotation.Nullable
    @Override
    public net.minecraft.world.level.block.entity.BlockEntity newBlockEntity(
            net.minecraft.core.BlockPos pos, net.minecraft.world.level.block.state.BlockState state) {
        return new com.carnis.mod.block.entity.HiveStructureBlockEntity(pos, state);
    }

    @Override
    protected GrowingPlantHeadBlock getHeadBlock() {
        return (GrowingPlantHeadBlock) ModBlocks.SPORE_TENDRILS.get();
    }

    @Override
    protected Block getBodyBlock() {
        return this;
    }

    @Override
    protected boolean canAttachTo(BlockState state) {
        return state.is(ModBlocks.LIVING_FLESH.get())
                || state.is(ModBlocks.OSSIFIED_FLESH.get())
                || state.is(ModBlocks.FIREPROOF_FLESH.get())
                || state.is(ModBlocks.FLESH_BULB.get());
    }
}
