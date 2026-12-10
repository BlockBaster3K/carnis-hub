import com.carnis.mod.economy.GrowthBoostPolicy;
public final class GrowthBoostPolicyTest {
    private static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    public static void main(String[] args) {
        check(GrowthBoostPolicy.RADIUS == 32, "boost reaches normal heart infection radius");
        check(GrowthBoostPolicy.canAttempt(0, 100), "free growth works below reserve");
        check(GrowthBoostPolicy.canAttempt(104, 100), "free growth works without paid action funds");
        check(GrowthBoostPolicy.canAttempt(105, 100), "one paid action available");
        check(!GrowthBoostPolicy.canAttempt(-1, 0) && !GrowthBoostPolicy.canAttempt(Long.MAX_VALUE, -1), "invalid balances refused");
        check(GrowthBoostPolicy.count(1000) == 24 && GrowthBoostPolicy.count(3) == 3 && GrowthBoostPolicy.count(0) == 0, "bounded scan");
        for (int size = 0; size <= 130; size++) {
            int cursor = 0; boolean[] seen = new boolean[size];
            for (int pulse = 0; pulse < 12; pulse++) {
                boolean[] once = new boolean[size];
                for (int i = 0; i < GrowthBoostPolicy.count(size); i++) {
                    int index = GrowthBoostPolicy.scheduledIndex(cursor, i, size);
                    check(index >= 0 && index < size && !once[index], "valid unique scheduled source");
                    once[index] = true; seen[index] = true;
                }
                for (int i = 0; i < GrowthBoostPolicy.priorityCount(size); i++) check(once[i], "nearest prefix scheduled");
                cursor = GrowthBoostPolicy.nextScheduledCursor(cursor, GrowthBoostPolicy.count(size), size);
            }
            for (boolean visited : seen) check(visited, "stable sources eventually scheduled");
        }
        check(GrowthBoostPolicy.nextScheduledCursor(5, 8, 80) == 5, "abort in priority keeps suffix cursor");
        check(GrowthBoostPolicy.nextScheduledCursor(5, 15, 80) == 8, "abort advances only processed suffix");
        check(GrowthBoostPolicy.scheduledIndex(Integer.MAX_VALUE, 12, 80) >= 12, "large cursor wraps safely");
        check(GrowthBoostPolicy.liveSurface(true,true,true,true,false), "open soil is live");
        check(GrowthBoostPolicy.liveSurface(true,true,true,false,true), "source above is removed by conversion");
        check(!GrowthBoostPolicy.liveSurface(false,true,true,true,false), "random tick keeps adaptation mapping");
        check(!GrowthBoostPolicy.liveSurface(true,false,true,true,false), "stone is not soil");
        check(!GrowthBoostPolicy.liveSurface(true,true,false,true,true), "unloaded denied");
        check(!GrowthBoostPolicy.liveSurface(true,true,true,false,false), "covered soil keeps adaptation mapping");
        System.out.println("GrowthBoostPolicyTest: PASS (pure policy; not a Forge world test)");
    }
}
