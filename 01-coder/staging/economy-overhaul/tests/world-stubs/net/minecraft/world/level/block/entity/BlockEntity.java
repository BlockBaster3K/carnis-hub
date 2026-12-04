package net.minecraft.world.level.block.entity;
import net.minecraft.nbt.CompoundTag;
public class BlockEntity {
    public int value; public boolean removed;
    public boolean isRemoved() { return removed; }
    public CompoundTag saveWithoutMetadata() { var t = new CompoundTag(); t.value = value; return t; }
    public void load(CompoundTag tag) { value = tag.value; }
    public void setChanged() { }
}
