package com.carnis.mod.economy;

import java.util.Objects;

/**
 * Conservative evidence classifier. The caller must supply authoritative
 * observations, including verified entity/chunk loading; a missing lookup is
 * UNKNOWN unless absence has actually been proven. No world access occurs here.
 */
public final class PromotionEvidence {
    public enum Observation { MATCH, ABSENT_CONFIRMED, CONFLICT, UNKNOWN }
    private PromotionEvidence() { }
    public static HivePromotionJournal.Evidence classify(Observation parent, Observation first,
                                                         Observation second, Observation nexus) {
        Objects.requireNonNull(parent); Objects.requireNonNull(first); Objects.requireNonNull(second); Objects.requireNonNull(nexus);
        if (parent == Observation.ABSENT_CONFIRMED && first == Observation.MATCH && second == Observation.MATCH && nexus == Observation.MATCH)
            return HivePromotionJournal.Evidence.TRANSFORMED;
        if (parent == Observation.MATCH && first == Observation.ABSENT_CONFIRMED
                && second == Observation.ABSENT_CONFIRMED && nexus == Observation.ABSENT_CONFIRMED)
            return HivePromotionJournal.Evidence.ORIGINAL_ONLY;
        return HivePromotionJournal.Evidence.UNKNOWN;
    }
}
