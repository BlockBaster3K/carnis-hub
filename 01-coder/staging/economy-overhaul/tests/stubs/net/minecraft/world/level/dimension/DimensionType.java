package net.minecraft.world.level.dimension;
import java.nio.file.Path;
public final class DimensionType {
    public static Path getStorageFolder(String key, Path root) { return "overworld".equals(key) ? root : root.resolve(key); }
}
