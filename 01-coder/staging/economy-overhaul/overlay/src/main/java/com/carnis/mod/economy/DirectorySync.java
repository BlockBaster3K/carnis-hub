package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import java.io.IOException;
import java.nio.channels.FileChannel;
import java.nio.file.AccessDeniedException;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Locale;
import java.util.concurrent.atomic.AtomicBoolean;

/** Directory fsync is unavailable through Java's normal file channel on Windows.
 * Files are still individually forced and publication remains atomic where supported;
 * without a directory barrier, metadata durability after power loss is weaker. */
final class DirectorySync {
    @FunctionalInterface interface Opener { FileChannel open(Path directory) throws IOException; }
    private static final AtomicBoolean WARNED = new AtomicBoolean();
    private DirectorySync() { }
    static void sync(Path directory) throws IOException {
        sync(directory, System.getProperty("os.name", "").toLowerCase(Locale.ROOT).startsWith("windows"),
                path -> FileChannel.open(path, StandardOpenOption.READ));
    }
    static void sync(Path directory, boolean windows, Opener opener) throws IOException {
        final FileChannel channel;
        try { channel = opener.open(directory); }
        catch (AccessDeniedException denied) {
            if (!windows) throw denied;
            // Windows does not allow ordinary Java FileChannel directory opens.
            // This can also hide a real ACL denial for the directory barrier;
            // subsequent file operations must still independently succeed.
            if (WARNED.compareAndSet(false, true))
                CarnisMod.LOGGER.warn("[CarnisEconomy] event=directory_sync_unavailable platform=windows path={} reason={} crash_durability=weaker", directory, denied.toString());
            return;
        }
        // Do not swallow any error from force/close, even on Windows.
        try (channel) { channel.force(true); }
    }
}
