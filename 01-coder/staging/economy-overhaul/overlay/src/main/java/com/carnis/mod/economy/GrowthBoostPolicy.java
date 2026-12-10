package com.carnis.mod.economy;

/** Pure scheduling policy. Actual mutations must independently journal and enforce their costs. */
public final class GrowthBoostPolicy {
    public static final int MAX_SOURCES_PER_PULSE = 24;
    public static final int RADIUS = 32;
    private GrowthBoostPolicy() { }
    public static boolean canAttempt(long available, long reserve) {
        return available >= 0 && reserve >= 0;
    }
    public static boolean liveSurface(boolean boosted, boolean soil, boolean aboveLoaded,
                                      boolean aboveAir, boolean aboveIsSource) {
        return boosted && soil && aboveLoaded && (aboveAir || aboveIsSource);
    }
    // The caller sorts sources by distance, then a deterministic position tie-breaker.
    // Reserve half the pulse for a rotating suffix, so blocked near sources do
    // not permanently exclude distant sources. Fairness assumes a stable list.
    public static int priorityCount(int size) {
        return size <= MAX_SOURCES_PER_PULSE ? Math.max(0, size) : MAX_SOURCES_PER_PULSE / 2;
    }
    public static int scheduledIndex(int cursor, int offset, int size) {
        if (size <= 0 || offset < 0 || offset >= count(size)) throw new IllegalArgumentException("invalid window");
        int priority = priorityCount(size);
        return offset < priority ? offset : priority + index(cursor, offset - priority, size - priority);
    }
    public static int nextScheduledCursor(int cursor, int processed, int size) {
        if (size <= MAX_SOURCES_PER_PULSE) return 0;
        int priority = priorityCount(size);
        return index(cursor, Math.max(0, processed - priority), size - priority);
    }
    public static int count(int size) { return Math.max(0, Math.min(size, MAX_SOURCES_PER_PULSE)); }
    public static int index(int cursor, int offset, int size) {
        if (size <= 0 || offset < 0) throw new IllegalArgumentException("invalid window");
        return (int) Math.floorMod((long) cursor + offset, (long) size);
    }
    public static int next(int cursor, int processed, int size) {
        return size <= 0 ? 0 : index(cursor, processed, size);
    }
}
