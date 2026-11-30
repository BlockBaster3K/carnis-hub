package com.carnis.mod.block;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;

/** Панцирь Нервного Купола: толстая живая плита. */
public class NerveDomeShellBlock extends Block {
    public NerveDomeShellBlock(BlockBehaviour.Properties properties) { super(properties); }

    /**
     * Панцирь рисует себя обычной моделью ({@code cube_all} с
     * {@code nerve_dome_shell.png}). Изначально (MASTER OVERHAUL) он был
     * невидим — весь купол рисовал BER ядра; по игровому тесту владельца
     * 2026-11-29 панцирь обязан быть виден и при установке игроком, и при
     * появлении от органа. Откат до невидимого — вернуть
     * {@code RenderShape.INVISIBLE}.
     */

    /**
     * Купол держится ядром: нет ядра по диагонали — панцирь распадается,
     * как наконечник Плеты опадает вместе с основанием. Иначе невидимые
     * блоки остались бы в мире навсегда.
     */
    @Override public void neighborChanged(BlockState state, Level level, BlockPos pos, Block block, BlockPos from, boolean moving) {
        if (hasCore(level, pos)) return;
        level.destroyBlock(pos, false);
    }

    /** Есть ли ядро купола в одной из четырёх диагональных клеток того же уровня. */
    private static boolean hasCore(Level level, BlockPos pos) {
        for (int dx : new int[]{-1, 1}) {
            for (int dz : new int[]{-1, 1}) {
                if (level.getBlockState(pos.offset(dx, 0, dz)).is(com.carnis.mod.init.ModBlocks.NERVE_DOME_CORE.get())) {
                    return true;
                }
            }
        }
        return false;
    }
}
