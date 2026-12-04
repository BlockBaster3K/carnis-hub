package com.carnis.mod.economy;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.channels.FileChannel;
import java.nio.file.StandardOpenOption;
public final class BoundedInputStreamTest {
    static void check(boolean b, String s) { if (!b) throw new AssertionError(s); }
    public static void main(String[] args) throws Exception {
        try (var in = new BoundedInputStream(new ByteArrayInputStream(new byte[]{1,2,3}), 3)) {
            check(in.read() == 1 && in.skip(1) == 1 && in.read() == 3 && in.read() == -1, "exact limit");
        }
        try (var in = new BoundedInputStream(new ByteArrayInputStream(new byte[]{1,2,3,4}), 3)) {
            byte[] data = new byte[9]; check(in.read(data, 2, 8-2) == 3, "array limited");
            try { in.read(); throw new AssertionError("over limit"); } catch (IOException expected) { }
        }
        try (var in = new BoundedInputStream(new ByteArrayInputStream(new byte[]{1,2}), 1)) {
            try { in.skip(2); throw new AssertionError("skip escaped limit"); } catch (IOException expected) { }
        }
        Path f = Files.createTempFile("carnis-large-snapshot-", ".dat");
        try {
            try (var channel = FileChannel.open(f, StandardOpenOption.WRITE)) {
                channel.position(HiveEconomyData.MAX_COMPRESSED_BYTES); channel.write(java.nio.ByteBuffer.wrap(new byte[]{0}));
            }
            try { HiveEconomyData.openExisting(f); throw new AssertionError("oversize accepted"); }
            catch (IOException expected) { check(expected.getMessage().contains("size limit"), "size error"); }
            check(Files.size(f) == HiveEconomyData.MAX_COMPRESSED_BYTES + 1, "oversize kept untouched");
        } finally { Files.deleteIfExists(f); }
        System.out.println("BoundedInputStreamTest: PASS (stream and compressed file limit)");
    }
}
