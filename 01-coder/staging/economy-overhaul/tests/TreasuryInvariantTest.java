import com.carnis.mod.economy.TreasuryLedger;
import com.carnis.mod.economy.TreasuryLedger.Priority;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.UUID;

/** Seeded randomized model checks conservation, isolation, reserve and roundtrips. */
public final class TreasuryInvariantTest {
    record Hold(int hive, long amount) { }
    static void check(boolean value, String message) { if (!value) throw new AssertionError(message); }
    public static void main(String[] args) {
        Random random = new Random(870434L);
        UUID[] hives = {UUID.randomUUID(), UUID.randomUUID()};
        long[] available = {100, 200}, held = {0, 0};
        Map<UUID, Hold> holds = new HashMap<>();
        TreasuryLedger ledger = new TreasuryLedger();
        ledger.create(hives[0], 100, 50); ledger.create(hives[1], 200, 50);
        for (int i = 0; i < 20000; i++) {
            int hive = random.nextInt(2), action = random.nextInt(5);
            long amount = random.nextInt(40) + 1;
            if (action == 0) {
                check(ledger.credit(hives[hive], amount), "credit"); available[hive] += amount;
            } else if (action == 1 || action == 2) {
                Priority priority = action == 1 ? Priority.GROWTH : Priority.EMERGENCY;
                UUID tx = new UUID(random.nextLong(), random.nextLong());
                boolean expected = amount <= available[hive]
                        && (priority == Priority.EMERGENCY || available[hive] - amount >= 50);
                check(ledger.tryReserve(hives[hive], tx, amount, priority) == expected, "reserve");
                if (expected) { available[hive] -= amount; held[hive] += amount; holds.put(tx, new Hold(hive, amount)); }
            } else if (!holds.isEmpty()) {
                List<UUID> ids = new ArrayList<>(holds.keySet());
                UUID tx = ids.get(random.nextInt(ids.size())); Hold h = holds.remove(tx);
                if (action == 3) {
                    check(ledger.commit(tx), "commit"); held[h.hive()] -= h.amount();
                } else {
                    check(ledger.refund(tx), "refund"); held[h.hive()] -= h.amount(); available[h.hive()] += h.amount();
                }
            }
            if (i % 37 == 0) {
                var s = ledger.snapshot(); ledger = TreasuryLedger.restore(s.accounts(), s.holds(), s.imports());
            }
            for (int h = 0; h < 2; h++) {
                check(ledger.available(hives[h]) == available[h], "available at " + i);
                check(ledger.held(hives[h]) == held[h], "held at " + i);
            }
        }
        System.out.println("TreasuryInvariantTest: PASS (20,000 deterministic operations)");
    }
}
