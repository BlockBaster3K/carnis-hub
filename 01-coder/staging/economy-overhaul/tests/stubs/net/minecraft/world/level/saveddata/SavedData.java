package net.minecraft.world.level.saveddata;
import net.minecraft.nbt.CompoundTag;
public abstract class SavedData {
    private boolean dirty;
    public abstract CompoundTag save(CompoundTag tag);
    public void setDirty() { dirty = true; }
    public void setDirty(boolean value) { dirty = value; }
    public void save(java.io.File file) { }
    public boolean isDirty() { return dirty; }
}
