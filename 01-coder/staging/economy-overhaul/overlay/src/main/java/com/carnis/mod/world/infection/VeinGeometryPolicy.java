package com.carnis.mod.world.infection;

import java.util.Collection;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;
import java.util.Set;

/** Pure tier calculation on a complete, bounded and ownership-filtered world snapshot.
 * The caller must not supply a partial snapshot as if it were complete. */
public final class VeinGeometryPolicy {
    public record Pos(int x, int y, int z) {
        long distance(Pos other) {
            return Math.abs((long)x-other.x) + Math.abs((long)y-other.y) + Math.abs((long)z-other.z);
        }
        boolean neighbour(Pos other) {
            return !equals(other) && Math.abs((long)x-other.x)<=1 && Math.abs((long)y-other.y)<=1 && Math.abs((long)z-other.z)<=1;
        }
    }
    private VeinGeometryPolicy() { }

    /**
     * Four-face contact gives T4. Otherwise, each strictly outward vein can raise the
     * tier of its predecessor; equal-distance neighbours do not. Jammed cells may
     * mature after a caller-supplied, uninterrupted 600 loaded ticks.
     * An empty anchor set is unknown, not permission to assign a speculative tier.
     */
    public static Map<Pos,Integer> calculate(Collection<Pos> veins, Collection<Pos> flesh,
                                              Set<Pos> jammed, Map<Pos,Long> stableTicks) {
        return calculate(veins, flesh, flesh, jammed, stableTicks);
    }
    /** Anchors may contain temporary seeded soil; only actual flesh counts as enclosing contact. */
    public static Map<Pos,Integer> calculate(Collection<Pos> veins, Collection<Pos> anchorPoints,
                                              Collection<Pos> actualFlesh, Set<Pos> jammed, Map<Pos,Long> stableTicks) {
        Set<Pos> nodes = Set.copyOf(veins), anchors = Set.copyOf(anchorPoints), flesh = Set.copyOf(actualFlesh);
        if (anchors.isEmpty()) return Map.of();
        Map<Pos, Long> distances = new HashMap<>();
        Map<Pos, Integer> tiers = new HashMap<>();
        for (Pos node : nodes) {
            long distance = Long.MAX_VALUE; int faces = 0;
            for (Pos anchor : anchors) distance = Math.min(distance, node.distance(anchor));
            for (Pos anchor : flesh) if (node.distance(anchor) == 1) faces++;
            distances.put(node, distance);
            tiers.put(node, Math.max(1, Math.min(4, faces)));
        }
        // Strictly increasing distance makes edges acyclic; three rounds suffice for T4.
        for (int pass=0; pass<3; pass++) {
            Map<Pos,Integer> next = new HashMap<>(tiers);
            for (Pos node : nodes) for (int x=-1; x<=1; x++) for (int y=-1; y<=1; y++) for (int z=-1; z<=1; z++) {
                if (x==0 && y==0 && z==0) continue;
                Pos other = new Pos(node.x()+x, node.y()+y, node.z()+z);
                Long otherDistance = distances.get(other);
                if (otherDistance != null && otherDistance > distances.get(node))
                    next.put(node, Math.min(4, Math.max(next.get(node), 1 + tiers.get(other))));
            }
            tiers = next;
        }
        for (Pos node : new HashSet<>(jammed)) {
            if (nodes.contains(node) && stableTicks.getOrDefault(node, 0L) >= 600L) tiers.put(node, 4);
        }
        return Map.copyOf(tiers);
    }
}
