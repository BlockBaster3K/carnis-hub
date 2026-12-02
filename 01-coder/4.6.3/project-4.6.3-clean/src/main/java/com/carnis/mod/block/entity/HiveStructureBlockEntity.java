package com.carnis.mod.block.entity;

import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Маркерная блок-сущность «структур Улья» — пилон, котёл, рёберный бастион,
 * споровые жгуты (голова и тело).
 *
 * <p>Логика блок-сущности НЕ нужна: тика нет, NBT не сохраняется, синка не
 * требуется. Единственная цель — существование блок-сущности, на которую
 * привязывается {@code HiveStructureRenderer}: он дорисовывает
 * эмиссивный циан-шов ({@code *_glowmask.png}) в полный яркость поверх
 * статичной модели. Базовая модель блока при этом остаётся видимой
 * ({@code getRenderShape} — MODEL, ванильный путь), как у
 * {@code FleshBlock}/{@code FleshBulbBlock}.
 *
 * <p>5 блоков делят один тип блок-сущности (паттерн {@code FLESH_TRANSITION}).
 */
public final class HiveStructureBlockEntity extends BlockEntity {
    public HiveStructureBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.HIVE_STRUCTURE.get(), pos, state);
    }
}
