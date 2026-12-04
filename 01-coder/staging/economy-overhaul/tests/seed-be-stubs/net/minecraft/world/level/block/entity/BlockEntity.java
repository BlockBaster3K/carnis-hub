package net.minecraft.world.level.block.entity;
import net.minecraft.core.BlockPos; import net.minecraft.nbt.CompoundTag; import net.minecraft.world.level.block.state.BlockState;
public class BlockEntity { private final BlockState state; public BlockEntity(Object type,BlockPos pos,BlockState state){this.state=state;} public BlockState getBlockState(){return state;} protected void saveAdditional(CompoundTag t){} public void load(CompoundTag t){} public void setChanged(){} }
