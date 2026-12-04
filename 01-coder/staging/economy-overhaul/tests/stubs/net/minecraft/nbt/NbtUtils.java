package net.minecraft.nbt;
public final class NbtUtils {
    public static void addCurrentDataVersion(CompoundTag tag) { tag.putInt("DataVersion", 1); }
}
