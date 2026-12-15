package com.carnis.mod.economy;

import java.util.Objects;
import java.util.function.LongSupplier;

/** Bounded sphere traversal and conservative completion gate, not wired to the world yet.
 * The supplied epoch MUST change on every relevant world, chunk availability,
 * protection or ownership change; it must not wrap or be reset during a sweep.
 * Without such an authoritative epoch, COMPLETE is not evidence of fullness. */
public final class StableCoverageSweep {
    public enum Cell { OWN_FLESH, EXEMPT, GAP, UNLOADED_OR_UNKNOWN }
    public enum Status { RUNNING, COMPLETE, GAP, UNKNOWN, STALE }
    @FunctionalInterface public interface Classifier { Cell classify(int dx, int dy, int dz); }
    private final int radius;
    private final long radiusSquared, epoch;
    private int x, y, z;
    private Status status = Status.RUNNING;

    public StableCoverageSweep(int radius, long epoch) {
        if (radius < 0 || radius > 30_000_000) throw new IllegalArgumentException("invalid radius");
        this.radius=radius; this.radiusSquared=(long)radius*radius; this.epoch=epoch;
        this.x=-radius; this.y=-radius; this.z=-radius;
    }
    /** At most budget cube positions per call, including points outside the sphere. */
    public Status step(int budget, LongSupplier currentEpoch, Classifier classifier) {
        if (budget < 1) throw new IllegalArgumentException("positive budget required");
        Objects.requireNonNull(currentEpoch); Objects.requireNonNull(classifier);
        if (status != Status.RUNNING) return status;
        if (currentEpoch.getAsLong() != epoch) return status=Status.STALE;
        for (int i=0; i<budget; i++) {
            if ((long)x*x + (long)y*y + (long)z*z <= radiusSquared) {
                Cell cell = classifier.classify(x,y,z);
                // A concurrent change during classification invalidates even a positive result.
                if (currentEpoch.getAsLong() != epoch) return status=Status.STALE;
                if (cell == null || cell == Cell.UNLOADED_OR_UNKNOWN) return status=Status.UNKNOWN;
                if (cell == Cell.GAP) return status=Status.GAP;
            }
            if (!advance()) {
                return status = currentEpoch.getAsLong() == epoch ? Status.COMPLETE : Status.STALE;
            }
        }
        return status;
    }
    /** Recheck immediately before committing an expansion on the same world thread. */
    public boolean validAtCommit(LongSupplier currentEpoch) {
        Objects.requireNonNull(currentEpoch);
        return status == Status.COMPLETE && currentEpoch.getAsLong() == epoch;
    }
    private boolean advance() {
        if (z < radius) { z++; return true; }
        z=-radius;
        if (y < radius) { y++; return true; }
        y=-radius;
        if (x < radius) { x++; return true; }
        return false;
    }
}
