package com.carnis.mod.block;

import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Зазор между блоками флоры на плоти.
 *
 * <p>Заказчик (2026-11-28): флора — нервный мох, скопления пустул и споровые
 * ростки — покрывает абсолютно всю территорию плоти; корректно оставлять
 * пространство между блоками флоры. Единое правило: в кубе 3×3×3 (±1 по
 * осям) вокруг клетки появления не должно быть ни одного блока флоры любого
 * вида. Та же мера, что принята для жил (см. {@code FleshVeinsBlock#spacingOk}).
 *
 * <p>Проверка применяется к естественному появлению (случайный тик плоти и
 * распространение мха). Мировая генерация ставит флору точечно при моблинге
 * улья — ей не мешаем.
 */
public final class FloraSpacing {
    private FloraSpacing() {
    }

    /** В кубе 3×3×3 вокруг {@code pos} (кроме самой клетки) есть флора? */
    public static boolean floraNearby(BlockGetter level, BlockPos pos) {
        int minY = level.getMinBuildHeight();
        int maxY = level.getMaxBuildHeight();
        for (int dx = -1; dx <= 1; dx++) {
            for (int dy = -1; dy <= 1; dy++) {
                for (int dz = -1; dz <= 1; dz++) {
                    if (dx == 0 && dy == 0 && dz == 0) continue;
                    int y = pos.getY() + dy;
                    if (y < minY || y >= maxY) continue;
                    if (isFlora(level.getBlockState(pos.offset(dx, dy, dz)))) return true;
                }
            }
        }
        return false;
    }

    /** Блок флоры плоти (включая мясную луковицу). */
    public static boolean isFlora(BlockState state) {
        return state.is(ModBlocks.NEURAL_MOSS.get())
                || state.is(ModBlocks.SPORE_SPROUT.get())
                || state.is(ModBlocks.PUSTULE_CLUSTER.get())
                || state.is(ModBlocks.FLESH_BULB.get());
    }
}
