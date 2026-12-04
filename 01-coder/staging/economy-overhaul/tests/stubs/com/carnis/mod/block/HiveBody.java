package com.carnis.mod.block; import net.minecraft.world.level.block.state.BlockState; import com.carnis.mod.init.ModBlocks;
public class HiveBody { public static boolean isFlesh(BlockState s){return s.is(ModBlocks.LIVING_FLESH.get());} }
