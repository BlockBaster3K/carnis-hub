import com.carnis.mod.economy.StableCoverageSweep;
import static com.carnis.mod.economy.StableCoverageSweep.*;
import java.util.concurrent.atomic.AtomicLong;
import java.util.concurrent.atomic.AtomicInteger;

/** Pure traversal/epoch policy; this test does not prove real-world change tracking. */
public final class StableCoverageSweepTest {
    static void check(boolean b,String m) { if (!b) throw new AssertionError(m); }
    public static void main(String[] args) {
        var epoch=new AtomicLong(1);var visits=new AtomicInteger();var s=new StableCoverageSweep(1,1);
        Status status=Status.RUNNING;
        while(status==Status.RUNNING) {
            int before=visits.get();
            status=s.step(2,epoch::get,(x,y,z)->{visits.incrementAndGet();return Cell.OWN_FLESH;});
            check(visits.get()-before<=2,"per-call budget");
        }
        check(status==Status.COMPLETE && visits.get()==7,"radius-one sphere covers seven cells, not cube");
        check(s.validAtCommit(epoch::get),"completed stable scan is eligible for commit");
        epoch.incrementAndGet();check(!s.validAtCommit(epoch::get),"change after scan invalidates commit");epoch.set(1);
        s=new StableCoverageSweep(0,1);
        check(s.step(1,epoch::get,(x,y,z)->Cell.EXEMPT)==Status.COMPLETE,"exempt cell accepted");
        s=new StableCoverageSweep(0,1);
        check(s.step(1,epoch::get,(x,y,z)->Cell.GAP)==Status.GAP,"eligible natural or foreign cell prevents completion");
        s=new StableCoverageSweep(0,1);
        check(s.step(1,epoch::get,(x,y,z)->Cell.UNLOADED_OR_UNKNOWN)==Status.UNKNOWN,"unknown cannot prove completion");
        s=new StableCoverageSweep(0,1);
        check(s.step(1,epoch::get,(x,y,z)->{epoch.incrementAndGet();return Cell.OWN_FLESH;})==Status.STALE,"change during scan invalidates proof");
        s=new StableCoverageSweep(0,epoch.get());epoch.incrementAndGet();
        check(s.step(1,epoch::get,(x,y,z)->Cell.EXEMPT)==Status.STALE,"change before resuming invalidates proof");
        s=new StableCoverageSweep(0,epoch.get());
        check(s.step(1,epoch::get,(x,y,z)->null)==Status.UNKNOWN,"missing classification fails closed");
        try { new StableCoverageSweep(-1,0); throw new AssertionError("invalid radius accepted"); } catch(IllegalArgumentException expected) { }
        try { new StableCoverageSweep(0,0).step(0,epoch::get,(x,y,z)->Cell.EXEMPT);throw new AssertionError("zero budget accepted"); } catch(IllegalArgumentException expected) { }
        System.out.println("StableCoverageSweepTest: PASS (pure policy; no world epoch or gameplay)");
    }
}
