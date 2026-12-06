import com.carnis.mod.economy.GrowthBoostPolicy;
public final class GrowthBoostPolicyTest {
    private static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    public static void main(String[] args) {
        check(GrowthBoostPolicy.RADIUS == 32, "boost reaches normal heart infection radius");
        check(!GrowthBoostPolicy.canAttempt(100, 100), "reserve protected");
        check(!GrowthBoostPolicy.canAttempt(104, 100), "less than an action");
        check(GrowthBoostPolicy.canAttempt(105, 100), "one paid action available");
        check(!GrowthBoostPolicy.canAttempt(-1, 0) && !GrowthBoostPolicy.canAttempt(Long.MAX_VALUE, -1), "invalid balances refused");
        check(GrowthBoostPolicy.count(1000) == 24 && GrowthBoostPolicy.count(3) == 3 && GrowthBoostPolicy.count(0) == 0, "bounded scan");
        int start = 0; boolean[] seen = new boolean[55];
        for (int pulse=0; pulse<3; pulse++) {
            for (int i=0; i<GrowthBoostPolicy.count(seen.length); i++) seen[GrowthBoostPolicy.index(start,i,seen.length)] = true;
            start = GrowthBoostPolicy.next(start, GrowthBoostPolicy.count(seen.length), seen.length);
        }
        for (boolean visited : seen) check(visited,"rotation reaches every stable source");
        check(GrowthBoostPolicy.waitTicks(true)==40 && GrowthBoostPolicy.waitTicks(false)==200, "boost timer only for extra pulse");
        check(GrowthBoostPolicy.liveSurface(true,true,true,true,false), "open soil is live");
        check(GrowthBoostPolicy.liveSurface(true,true,true,false,true), "source above is removed by conversion");
        check(!GrowthBoostPolicy.liveSurface(false,true,true,true,false), "random tick keeps adaptation mapping");
        check(!GrowthBoostPolicy.liveSurface(true,false,true,true,false), "stone is not soil");
        check(!GrowthBoostPolicy.liveSurface(true,true,false,true,true), "unloaded denied");
        check(!GrowthBoostPolicy.liveSurface(true,true,true,false,false), "covered soil keeps adaptation mapping");
        System.out.println("GrowthBoostPolicyTest: PASS (pure policy; not a Forge world test)");
    }
}
