import com.carnis.mod.economy.HivePromotionJournal.Evidence;
import com.carnis.mod.economy.PromotionEvidence;
import com.carnis.mod.economy.PromotionEvidence.Observation;
public final class PromotionEvidenceTest {
    static void check(boolean v, String msg) { if (!v) throw new AssertionError(msg); }
    public static void main(String[] args) {
        int count = 0, transformed = 0, original = 0;
        for (Observation p : Observation.values()) for (Observation a : Observation.values())
            for (Observation b : Observation.values()) for (Observation n : Observation.values()) {
                Evidence e = PromotionEvidence.classify(p, a, b, n); count++;
                if (e == Evidence.TRANSFORMED) {
                    transformed++;
                    check(p == Observation.ABSENT_CONFIRMED && a == Observation.MATCH
                            && b == Observation.MATCH && n == Observation.MATCH, "false transformed");
                } else if (e == Evidence.ORIGINAL_ONLY) {
                    original++;
                    check(p == Observation.MATCH && a == Observation.ABSENT_CONFIRMED
                            && b == Observation.ABSENT_CONFIRMED && n == Observation.ABSENT_CONFIRMED, "false original");
                }
            }
        check(count == 256 && transformed == 1 && original == 1, "exhaustive observations");
        System.out.println("PromotionEvidenceTest: PASS (256 combinations)");
    }
}
