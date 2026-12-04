package net.minecraft.world.level;
import net.minecraft.core.BlockPos; import net.minecraft.world.level.block.state.BlockState; import net.minecraft.world.level.material.FluidState;
public class Level {
 public BlockState getBlockState(BlockPos p){return null;} public boolean isOutsideBuildHeight(BlockPos p){return false;} public boolean hasChunkAt(BlockPos p){return true;}
 public boolean setBlockAndUpdate(BlockPos p,BlockState s){return false;} public long getGameTime(){return 0;} public FluidState getFluidState(BlockPos p){return new FluidState();}
 public void playSound(Object pl,BlockPos p,Object s,Object cat,float v,float pitch){} public void scheduleTick(BlockPos p,Object fluid,int ticks){}
}
