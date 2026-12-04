package net.minecraft.nbt;
public class CompoundTag {
    public int value;
    public CompoundTag copy() { var t = new CompoundTag(); t.value = value; return t; }
    @Override public boolean equals(Object other) { return other instanceof CompoundTag t && value == t.value; }
    @Override public int hashCode() { return Integer.hashCode(value); }
}
