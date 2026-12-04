package net.minecraft.nbt;
import java.io.DataInput;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.ObjectInputStream;
import java.io.ObjectOutputStream;
import java.util.zip.GZIPOutputStream;
/** Test-only fake serialization; not a Minecraft NBT implementation. */
public final class NbtIo {
    public static boolean failWrites;
    public static CompoundTag read(DataInput input, NbtAccounter quota) throws IOException {
        if (!(input instanceof InputStream stream)) throw new IOException("not a stream");
        try {
            ObjectInputStream in = new ObjectInputStream(stream);
            Object v = in.readObject(); if (!(v instanceof CompoundTag c)) throw new IOException("not compound"); return c;
        } catch (ClassNotFoundException e) { throw new IOException(e); }
    }
    public static void writeCompressed(CompoundTag tag, File file) throws IOException {
        if (failWrites) throw new IOException("injected failure");
        try (ObjectOutputStream out = new ObjectOutputStream(new GZIPOutputStream(new FileOutputStream(file)))) { out.writeObject(tag); }
    }
}
