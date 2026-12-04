package net.minecraft.world.level.block.entity;
import net.minecraft.core.BlockPos; import net.minecraft.world.level.block.state.BlockState; import net.minecraft.nbt.CompoundTag;
public class BlockEntity { protected final BlockPos worldPosition; public BlockEntity(Object t,BlockPos p,BlockState s){worldPosition=p;} protected void saveAdditional(CompoundTag t){} public void load(CompoundTag t){} public void setChanged(){} public CompoundTag saveForTest(){var t=new CompoundTag();saveAdditional(t);return t;} }
