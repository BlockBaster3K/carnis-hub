package com.carnis.mod.world.infection;
import com.carnis.mod.init.ModBlocks; import net.minecraft.world.level.block.Block; import net.minecraft.world.level.block.state.BlockState;
public class InfestationMappings {
 public enum Family { DIRT,NONE }
 public static Family familyOf(BlockState s){return s.is(net.minecraft.world.level.block.Blocks.DIRT) ? Family.DIRT : Family.NONE;}
 public static Block blockOf(Family f){return f==Family.DIRT? ModBlocks.VEINED_SOIL.get():null;}
 public static boolean isBufferZone(BlockState s){return com.carnis.mod.economy.TissueBufferEconomy.kind(s)!=null;}
 public static boolean isReinfectableBuffer(BlockState s){return s.is(ModBlocks.VEINED_SOIL.get())||s.is(ModBlocks.CALCIFIED_STONE.get())||s.is(ModBlocks.POROUS_BONE_BLOCK.get());}
 public static boolean isTerminalBuffer(BlockState s){return s.is(ModBlocks.NECROTIC_LOG.get())||s.is(ModBlocks.SPORE_MEMBRANE_LEAVES.get());}
 public static BlockState conversionTarget(com.carnis.mod.world.CarnisWorldData d,net.minecraft.util.RandomSource r,BlockState s){return ModBlocks.LIVING_FLESH.get().defaultBlockState();}
}