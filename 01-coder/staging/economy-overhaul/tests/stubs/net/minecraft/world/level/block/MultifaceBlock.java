package net.minecraft.world.level.block; import net.minecraft.core.Direction; import net.minecraft.world.level.block.state.BlockState;
public class MultifaceBlock { public static boolean hasFace(BlockState s,Direction d) { return s.testFace==d; } }
