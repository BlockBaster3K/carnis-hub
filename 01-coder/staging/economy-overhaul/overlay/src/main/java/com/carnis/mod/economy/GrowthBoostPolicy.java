package com.carnis.mod.economy;

/** Pure scheduling policy. Actual mutations must independently journal and enforce their costs. */
public final class GrowthBoostPolicy {
    public static final int MAX_SOURCES_PER_PULSE = 24;
    // Minimum supported by the current same-hive source gate. Expansion beyond
    // this requires a proven full-region scan and a separately verified gate.
    public static final int INITIAL_RADIUS = 64;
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
    public record Choice<T>(T source, int cursorAfter) { }
    /** Distinct sources required. Nearest half plus a rotating remainder;
     * a caller advances only after processing a choice. */
    public static <T> java.util.List<Choice<T>> choose(java.util.List<T> sources,
            java.util.Comparator<T> nearest, int cursor) {
        int size = sources.size(), budget = count(size), priority = priorityCount(size);
        if (size == 0) return java.util.List.of();
        java.util.PriorityQueue<T> top = new java.util.PriorityQueue<>(priority, nearest.reversed());
        for (T source : sources) {
            if (top.size() < priority) top.add(source);
            else if (nearest.compare(source, top.peek()) < 0) { top.remove(); top.add(source); }
        }
        java.util.List<T> first = new java.util.ArrayList<>(top);
        first.sort(nearest);
        java.util.Set<T> selected = new java.util.HashSet<>(first);
        int start = (int)Math.floorMod((long)cursor, (long)size);
        java.util.List<Choice<T>> result = new java.util.ArrayList<>(budget);
        for (T source : first) result.add(new Choice<>(source, size <= MAX_SOURCES_PER_PULSE ? 0 : start));
        for (int i = 0; i < size && result.size() < budget; i++) {
            int index = (int)(((long)start + i) % size);
            T source = sources.get(index);
            if (selected.add(source)) result.add(new Choice<>(source, (index + 1) % size));
        }
        return result;
    }
    public static int count(int size) { return Math.max(0, Math.min(size, MAX_SOURCES_PER_PULSE)); }

}
