package com.carnis.mod.economy;

import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.Map;

/** Bounded, temporary suppression after a proven rejected organ insertion.
 * This is a scheduling hint only: it does not alter economic holds or world state.
 */
public final class OrganSiteBackoff {
    static final int MAX_SITES = 32;
    public static final long RETRY_TICKS = 300L;
    private final Map<Long, Long> retryAt = new LinkedHashMap<>();
    private long lastTime = Long.MIN_VALUE;

    private void expire(long now) {
        if (lastTime != Long.MIN_VALUE && now < lastTime) retryAt.clear();
        lastTime = now;
        for (Iterator<Long> it = retryAt.values().iterator(); it.hasNext();) if (it.next() <= now) it.remove();
    }
    public boolean blocked(long position, long now) {
        expire(now);
        return retryAt.containsKey(position);
    }
    public void rejected(long position, long now) {
        expire(now);
        retryAt.remove(position);
        if (retryAt.size() == MAX_SITES) retryAt.remove(retryAt.keySet().iterator().next());
        retryAt.put(position, now > Long.MAX_VALUE - RETRY_TICKS ? Long.MAX_VALUE : now + RETRY_TICKS);
    }
    public void clear() { retryAt.clear(); lastTime = Long.MIN_VALUE; }
}
