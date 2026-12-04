package com.carnis.mod.economy;
import java.io.IOException;
import java.nio.file.AccessDeniedException;
import java.nio.file.Files;
import java.nio.file.Path;

/** Tests the platform fallback decision; actual Windows filesystem runs in CI. */
public final class DirectorySyncTest {
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("carnis-dir-sync-");
        try {
            DirectorySync.sync(dir, true, p -> { throw new AccessDeniedException(p.toString()); });
            try { DirectorySync.sync(dir, false, p -> { throw new AccessDeniedException(p.toString()); }); throw new AssertionError("non-Windows denial swallowed"); }
            catch (AccessDeniedException expected) { }
            try { DirectorySync.sync(dir, true, p -> { throw new IOException("other I/O failure"); }); throw new AssertionError("Windows I/O failure swallowed"); }
            catch (IOException expected) { if (!"other I/O failure".equals(expected.getMessage())) throw expected; }
            try { DirectorySync.sync(dir, true, p -> { throw new SecurityException("injected"); }); throw new AssertionError("security failure swallowed"); }
            catch (SecurityException expected) { }
            DirectorySync.sync(dir);
            System.out.println("DirectorySyncTest: PASS (simulated open errors and actual host filesystem)");
        } finally { Files.deleteIfExists(dir); }
    }
}
