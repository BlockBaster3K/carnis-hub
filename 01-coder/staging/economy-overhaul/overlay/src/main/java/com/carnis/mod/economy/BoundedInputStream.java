package com.carnis.mod.economy;

import java.io.FilterInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Objects;

/** Caps bytes actually returned; attempting to read past the cap fails closed. */
final class BoundedInputStream extends FilterInputStream {
    private long remaining;
    BoundedInputStream(InputStream input, long limit) {
        super(Objects.requireNonNull(input));
        if (limit < 0) throw new IllegalArgumentException("negative limit");
        remaining = limit;
    }
    @Override public int read() throws IOException {
        if (remaining == 0) {
            if (super.read() == -1) return -1;
            throw new IOException("Decompressed NBT size exceeds limit");
        }
        int v = super.read(); if (v >= 0) remaining--; return v;
    }
    @Override public int read(byte[] b, int off, int len) throws IOException {
        Objects.checkFromIndexSize(off, len, b.length);
        if (len == 0) return 0;
        if (remaining == 0) return read() == -1 ? -1 : 0;
        int n = super.read(b, off, (int) Math.min(remaining, len));
        if (n > 0) remaining -= n;
        return n;
    }
    @Override public long skip(long n) throws IOException {
        if (n <= 0) return 0;
        // Never permit bypassing the limit via FilterInputStream.skip.
        byte[] buf = new byte[4096]; long skipped = 0;
        while (skipped < n) {
            int r = read(buf, 0, (int) Math.min(n - skipped, buf.length));
            if (r < 0) break;
            skipped += r;
        }
        return skipped;
    }
    @Override public boolean markSupported() { return false; }
    @Override public synchronized void mark(int readlimit) { }
    @Override public synchronized void reset() throws IOException { throw new IOException("mark not supported"); }
}
