import com.carnis.mod.economy.PromotionSatelliteSelector;
import java.util.List;
import java.util.function.BiPredicate;

/** Pure scheduling logic; world and transaction checks are covered separately. */
public final class PromotionSatelliteSelectorTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    public static void main(String[] args) {
        var positions=List.of(0,-20,20);
        BiPredicate<Integer,Integer> apart=(a,b)->Math.abs(a-b)>=32;
        var a=PromotionSatelliteSelector.select(positions,0,p->true,apart);
        check(!a.found() && a.eligible()==3 && a.nextCursor()==1,"first anchor cannot starve valid pair");
        var b=PromotionSatelliteSelector.select(positions,a.nextCursor(),p->true,apart);
        check(b.found() && b.first()==-20 && b.second()==20,"second anchor finds pair missed by greedy selection");
        var c=PromotionSatelliteSelector.select(positions,2,p->p!=20,apart);
        check(!c.found() && c.eligible()==2,"ineligible cell cannot form pair");
        check(!PromotionSatelliteSelector.select(List.<Integer>of(),5,p->true,apart).found(),"empty set");
        check(PromotionSatelliteSelector.select(positions,Integer.MAX_VALUE,p->true,apart).nextCursor()>=0,"overflow-safe cursor");
        System.out.println("PromotionSatelliteSelectorTest: PASS (pure policy; stable list fairness only)");
    }
}
