package com.carnis.mod.economy;

/** Footprint check; the supplied predicate must not load chunks. */
public final class NexusGroundPolicy {
    @FunctionalInterface public interface Support { boolean solid(int x, int y, int z); }
    private NexusGroundPolicy() { }
    public static boolean supported(double x, double y, double z, double width, Support support) {
        if (support == null || !Double.isFinite(x) || !Double.isFinite(y) || !Double.isFinite(z)
                || !Double.isFinite(width) || width <= 0 || width > 4) return false;
        int x0=(int)Math.floor(x-width/2), x1=(int)Math.floor(x+width/2);
        int z0=(int)Math.floor(z-width/2), z1=(int)Math.floor(z+width/2), bottom=(int)Math.floor(y)-1;
        for (int cx=x0;cx<=x1;cx++) for (int cz=z0;cz<=z1;cz++)
            if (!support.solid(cx,bottom,cz)) return false;
        return true;
    }
}
