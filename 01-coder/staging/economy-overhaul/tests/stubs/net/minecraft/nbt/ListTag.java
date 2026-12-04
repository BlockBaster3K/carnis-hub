package net.minecraft.nbt;
import java.util.ArrayList;
public class ListTag extends Tag {
    private static final long serialVersionUID = 1L;
    private final ArrayList<CompoundTag> entries = new ArrayList<>();
    public void add(CompoundTag tag) { entries.add(tag); }
    public int size() { return entries.size(); }
    public CompoundTag getCompound(int i) { return entries.get(i); }
}
