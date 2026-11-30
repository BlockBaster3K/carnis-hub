package com.carnis.mod.block;

import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;

/**
 * Плоть, выдерживающая желудочный сок: «кислотная плоть». Полный куб,
 * высокая взрывостойкость, органический звук; намеренно без случайных
 * тиковых заражений — блок-барьер, а не орган.
 */
public class AcidFleshBlock extends Block {
    public AcidFleshBlock(BlockBehaviour.Properties properties) { super(properties); }
}
