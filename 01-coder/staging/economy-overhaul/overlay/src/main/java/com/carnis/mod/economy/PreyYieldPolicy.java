package com.carnis.mod.economy;

/** Initial experimental yields; not all prey and item paths use these yet. */
public final class PreyYieldPolicy {
    public enum Size { SMALL, NORMAL, LARGE }
    public enum Method { FEEDING, POOL, MAW, BASIN }
    private PreyYieldPolicy() { }
    public static long killAdvance(Size size) {
        return switch (size) { case SMALL -> 2; case NORMAL -> 5; case LARGE -> 8; };
    }
    public static long total(Size size, Method method) {
        return switch (size) {
            case SMALL -> switch (method) { case FEEDING -> 10; case POOL, BASIN -> 15; case MAW -> 20; };
            case NORMAL -> switch (method) { case FEEDING -> 20; case POOL, BASIN -> 30; case MAW -> 40; };
            case LARGE -> switch (method) { case FEEDING -> 35; case POOL, BASIN -> 50; case MAW -> 65; };
        };
    }
    /** Subtract every previously paid part of this specific prey; never award twice. */
    public static long remaining(Size size, Method method, long alreadyPaid) {
        if (alreadyPaid < 0) throw new IllegalArgumentException("negative paid amount");
        return Math.max(0L, total(size, method) - alreadyPaid);
    }
}
