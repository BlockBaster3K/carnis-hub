import com.carnis.mod.economy.GrowthBoostPolicy;
public final class GrowthBoostPolicyTest {
    private static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    public static void main(String[] args) {
        check(GrowthBoostPolicy.INITIAL_RADIUS == 64, "boost reaches satellite ring");
        check(GrowthBoostPolicy.canAttempt(0, 100), "free growth works below reserve");
        check(GrowthBoostPolicy.canAttempt(104, 100), "free growth works without paid action funds");
        check(GrowthBoostPolicy.canAttempt(105, 100), "one paid action available");
        check(!GrowthBoostPolicy.canAttempt(-1, 0) && !GrowthBoostPolicy.canAttempt(Long.MAX_VALUE, -1), "invalid balances refused");
        check(GrowthBoostPolicy.count(1000) == 24 && GrowthBoostPolicy.count(3) == 3 && GrowthBoostPolicy.count(0) == 0, "bounded scan");
        for (int size=0;size<=130;size++) {
            var sources=new java.util.ArrayList<Integer>();
            for (int i=size-1;i>=0;i--) sources.add(i);
            int cursor=0; boolean[] seen=new boolean[size];
            for (int pulse=0;pulse<12;pulse++) {
                var choices=GrowthBoostPolicy.choose(sources,java.util.Comparator.naturalOrder(),cursor);
                check(choices.size()==GrowthBoostPolicy.count(size),"new schedule size");
                var once=new java.util.HashSet<Integer>();
                for (var choice:choices) {
                    check(once.add(choice.source()),"no duplicate source per pulse");
                    seen[choice.source()]=true; cursor=choice.cursorAfter();
                }
                for (int i=0;i<GrowthBoostPolicy.priorityCount(size);i++) check(once.contains(i),"nearest prefix maintained");
            }
            for (boolean visited:seen) check(visited,"rotating suffix visits stable source list");
        }
        var many=new java.util.ArrayList<Integer>(); for(int i=0;i<80;i++) many.add(i);
        var partial=GrowthBoostPolicy.choose(many,java.util.Comparator.naturalOrder(),30);
        check(partial.get(0).cursorAfter()==30 && partial.get(11).cursorAfter()==30,"abort during priority does not advance suffix");
        check(partial.get(12).cursorAfter()==31,"cursor advances only after processed suffix source");
        check(GrowthBoostPolicy.liveSurface(true,true,true,true,false), "open soil is live");
        check(GrowthBoostPolicy.liveSurface(true,true,true,false,true), "source above is removed by conversion");
        check(!GrowthBoostPolicy.liveSurface(false,true,true,true,false), "random tick keeps adaptation mapping");
        check(!GrowthBoostPolicy.liveSurface(true,false,true,true,false), "stone is not soil");
        check(!GrowthBoostPolicy.liveSurface(true,true,false,true,true), "unloaded denied");
        check(!GrowthBoostPolicy.liveSurface(true,true,true,false,false), "covered soil keeps adaptation mapping");
        System.out.println("GrowthBoostPolicyTest: PASS (pure policy; not a Forge world test)");
    }
}
