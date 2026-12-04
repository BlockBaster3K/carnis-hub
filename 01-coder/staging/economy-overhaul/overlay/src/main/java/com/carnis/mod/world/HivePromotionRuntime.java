package com.carnis.mod.world;

/** Suppress autonomous heart-placement bursts during synchronous promotion/rollback. */
public final class HivePromotionRuntime {
    private static final ThreadLocal<Integer> DEPTH = ThreadLocal.withInitial(() -> 0);
    private HivePromotionRuntime() { }
    public static void enter() { DEPTH.set(DEPTH.get() + 1); }
    public static void exit() {
        int depth = DEPTH.get();
        if (depth <= 0) throw new IllegalStateException("promotion guard underflow");
        if (depth == 1) DEPTH.remove(); else DEPTH.set(depth - 1);
    }
    public static boolean active() { return DEPTH.get() > 0; }
}
