package com.carnis.mod.block; import net.minecraft.world.level.block.state.BlockState; import com.carnis.mod.init.ModBlocks;
public class FleshVeinsBlock { public static final int MAX_TIER=4, MIN_TIER=1; public static final Object TIER=new Object(); public static int tierOf(BlockState s){return s.testTier;} public static boolean isVein(BlockState s){return s.is(ModBlocks.FLESH_VEINS.get());} }
