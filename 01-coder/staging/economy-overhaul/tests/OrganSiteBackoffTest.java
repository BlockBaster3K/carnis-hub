import com.carnis.mod.economy.OrganSiteBackoff;

public final class OrganSiteBackoffTest {
    static void check(boolean value, String message) { if (!value) throw new AssertionError(message); }
    public static void main(String[] args) {
        var sites = new OrganSiteBackoff();
        check(!sites.blocked(1, 100), "fresh site available");
        sites.rejected(1, 100);
        check(sites.blocked(1, 100) && !sites.blocked(2, 100), "only rejected location delayed");
        check(sites.blocked(1, 399) && !sites.blocked(1, 400), "site retry after 300 ticks");
        sites.rejected(2, 500); check(sites.blocked(2, 501), "new rejection");
        check(!sites.blocked(2, 10), "clock rewind clears stale suppression");
        for (int i = 0; i < 40; i++) sites.rejected(i, 600);
        check(!sites.blocked(0, 600) && sites.blocked(39, 600), "oldest entries evicted at bounded capacity");
        sites.clear(); check(!sites.blocked(39, 600), "success clears old failures");
        sites.rejected(1, Long.MAX_VALUE - 1); check(sites.blocked(1, Long.MAX_VALUE - 1), "saturating time");
        check(!sites.blocked(1, Long.MAX_VALUE), "saturated deadline expires");
        System.out.println("OrganSiteBackoffTest: PASS (pure policy)");
    }
}
