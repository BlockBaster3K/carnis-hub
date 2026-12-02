package com.carnis.mod.block;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.pathfinder.BlockPathTypes;

/**
 * Обгорелая плоть (3.18.4): физически непроходима ни для кого (в отличие от
 * живой плоти, сквозь которую свои мобы фазят), поэтому узел внутри неё не
 * нужен никому. Ванильный путь-узел был бы WALKABLE (полный куб) — мобы
 * вставали бы в тупик и крутились у стены обгорелых гнёзд.
 */
public final class CharredFleshBlock extends Block implements net.minecraft.world.level.block.EntityBlock {
    @Override public net.minecraft.world.level.block.entity.BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return new com.carnis.mod.block.entity.HiveStructureBlockEntity(pos, state);
    }
    public CharredFleshBlock(BlockBehaviour.Properties properties) { super(properties); }

    @Override
    public BlockPathTypes getBlockPathType(BlockState state, BlockGetter level, BlockPos pos,
                                           @javax.annotation.Nullable net.minecraft.world.entity.Mob mob) {
        return BlockPathTypes.BLOCKED;
    }
}
