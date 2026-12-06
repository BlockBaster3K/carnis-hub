package com.carnis.mod.economy;

/** Pure scheduling policy. Actual mutations must independently journal and enforce their costs. */
public final class GrowthBoostPolicy {
    public static final int MAX_SOURCES_PER_PULSE = 24;
    public static final int RADIUS = 24;
    public static final long MIN_GROWTH_FUNDS = 5;
    private GrowthBoostPolicy() { }
    public static boolean canAttempt(long available, long reserve) {
        return available >= 0 && reserve >= 0 && available >= reserve
                && available - reserve >= MIN_GROWTH_FUNDS;
    }
    public static long waitTicks(boolean boosted) { return boosted ? 40L : 200L; }
    public static boolean liveSurface(boolean boosted, boolean soil, boolean aboveLoaded,
                                      boolean aboveAir, boolean aboveIsSource) {
        return boosted && soil && aboveLoaded && (aboveAir || aboveIsSource);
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
