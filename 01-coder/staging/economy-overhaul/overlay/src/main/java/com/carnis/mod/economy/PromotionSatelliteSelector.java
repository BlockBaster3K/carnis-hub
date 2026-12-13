package com.carnis.mod.economy;

import java.util.List;
import java.util.function.BiPredicate;
import java.util.function.Predicate;

/** Linear, rotating anchor selection. Does not load chunks or alter the world. */
public final class PromotionSatelliteSelector {
    private PromotionSatelliteSelector() { }
    public record Selection<T>(T first, T second, int nextCursor, int eligible) {
        public boolean found() { return first != null && second != null; }
    }
    public static <T> Selection<T> select(List<T> positions, int cursor,
                                          Predicate<T> eligible, BiPredicate<T,T> compatible) {
        int size = positions.size();
        if (size == 0) return new Selection<>(null, null, 0, 0);
        int start = (int)Math.floorMod((long)cursor, (long)size);
        T first = null; int firstIndex = -1, count = 0;
        for (int i = 0; i < size; i++) {
            int index = (int)(((long)start + i) % size);
            T candidate = positions.get(index);
            if (candidate == null || !eligible.test(candidate)) continue;
            count++;
            if (firstIndex < 0) { first = candidate; firstIndex = index; continue; }
            if (compatible.test(first, candidate))
                return new Selection<>(first, candidate, (firstIndex + 1) % size, count);
        }
        return new Selection<>(first, null, firstIndex < 0 ? 0 : (firstIndex + 1) % size, count);
    }
}
