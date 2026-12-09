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
        Set<Pos> nodes = Set.copyOf(veins), anchors = Set.copyOf(flesh);
        if (anchors.isEmpty()) return Map.of();
        Map<Pos, Long> distances = new HashMap<>();
        Map<Pos, Integer> tiers = new HashMap<>();
        for (Pos node : nodes) {
            long distance = Long.MAX_VALUE; int faces = 0;
            for (Pos anchor : anchors) { long d = node.distance(anchor); distance = Math.min(distance, d); if (d == 1) faces++; }
            distances.put(node, distance);
            tiers.put(node, Math.max(1, Math.min(4, faces)));
        }
        // Strictly increasing distance makes edges acyclic; three rounds suffice for T4.
        for (int pass=0; pass<3; pass++) {
            Map<Pos,Integer> next = new HashMap<>(tiers);
            for (Pos node : nodes) for (Pos other : nodes) {
                if (node.neighbour(other) && distances.get(other) > distances.get(node))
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
