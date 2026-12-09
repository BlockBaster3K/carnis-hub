import com.carnis.mod.economy.HiveEconomyData;
import com.carnis.mod.economy.HiveSpendJournal;
import com.carnis.mod.economy.HiveSpendJournal.Action;
import com.carnis.mod.economy.HiveSpendJournal.Evidence;
import com.carnis.mod.economy.HiveSpendJournal.Result;
import com.carnis.mod.economy.TreasuryLedger;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import java.util.UUID;
import java.nio.file.Files;
import java.nio.file.Path;
import java.io.IOException;
public final class HiveSpendInvariantTest {
    record Entry(HiveSpendJournal.Plan plan, int state) { } // 0 held; 1 spent; 2 refunded
    static void check(boolean x, String message) { if (!x) throw new AssertionError(message); }
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("carnis-spend-model-");
        try {
            UUID[] h = { UUID.randomUUID(), UUID.randomUUID(), UUID.randomUUID() };
            long[] available = {1000,1000,1000}, held = {0,0,0};
            HiveEconomyData seed = HiveEconomyData.emptyImage();
            for (UUID id : h) { seed.createHive(id,100); seed.credit(id,1000); }
            Path f = dir.resolve("data.dat"); HiveEconomyData data = HiveEconomyData.bootstrapNew(f, seed);
            Random random = new Random(4344059); List<Entry> operations = new ArrayList<>(); Action[] actions = Action.values();
            for (int step = 0; step < 6000; step++) {
                if (operations.isEmpty() || random.nextBoolean()) {
                    int account = random.nextInt(h.length); Action action = actions[random.nextInt(actions.length)];
                    UUID operation = UUID.randomUUID();
                    var p = action == Action.HEART_SEED_BUFFER || action == Action.HEART_SEED_FLESH
                            ? new HiveSpendJournal.Plan(operation, h[account], action, 0L,
                                    new net.minecraft.core.BlockPos(step * 10 + 1, 64, 0).asLong(), operation,
                                    new net.minecraft.core.BlockPos(step * 10, 65, 0).asLong(), UUID.randomUUID())
                            : action == Action.GROW_BULB
                            ? new HiveSpendJournal.Plan(operation, h[account], action, action.price(),
                                    new net.minecraft.core.BlockPos(step * 10, 64, 0).asLong(), operation,
                                    new net.minecraft.core.BlockPos(step * 10, 63, 0).asLong(), UUID.randomUUID())
                            : action == Action.BUILD_BULB
                            ? new HiveSpendJournal.Plan(operation, h[account], action, action.price(),
                                    new net.minecraft.core.BlockPos(step * 10, 64, 0).asLong(), operation,
                                    new net.minecraft.core.BlockPos(step * 10, 64, 0).asLong(), UUID.randomUUID())
                            : HiveSpendJournal.sourceAwareVein(action)
                            ? HiveSpendJournal.Plan.veinWithSource(UUID.randomUUID(), h[account], HiveSpendJournal.veinFace(action),
                                    new net.minecraft.core.BlockPos(step * 10, 64, 0).asLong(),
                                    new net.minecraft.core.BlockPos(step * 10 + 3, 64, 0).asLong(), UUID.randomUUID())
                            : action == Action.SEED_FLESH || action == Action.SEED_BUFFER || HiveSpendJournal.veinFace(action) != null || HiveSpendJournal.absorbFace(action) != null || HiveSpendJournal.reinfectFace(action) != null || action == Action.UPGRADE_DOME || action == Action.BULB_BIRTH || action == Action.BUILD_SPIRE || action == Action.BUILD_WHIP || action == Action.BUILD_BASIN_SMALL || action == Action.BUILD_BASIN_LARGE || action == Action.BUILD_BLOOMER || action == Action.BUILD_SYNAPTIC_PYLON || action == Action.BUILD_RIB_X || action == Action.BUILD_RIB_Z || HiveSpendJournal.heartSupported(action)
                            ? HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), h[account], action,
                                    new net.minecraft.core.BlockPos(step * 10, 64, 0).asLong(), UUID.randomUUID())
                            : HiveSpendJournal.Plan.initialPrice(UUID.randomUUID(), h[account], action);
                    boolean sufficient = available[account] >= p.cost() && (p.cost() == 0 || action.priority() == TreasuryLedger.Priority.EMERGENCY
                            || available[account] - p.cost() >= 100);
                    Result r = data.beginSpend(p);
                    check(r == (sufficient ? Result.APPLIED : Result.NO_FUNDS), "begin step " + step);
                    if (sufficient) { available[account] -= p.cost(); held[account] += p.cost(); operations.add(new Entry(p,0)); }
                } else {
                    int i = random.nextInt(operations.size()); Entry e = operations.get(i); var p = e.plan();
                    int account = 0; while (!h[account].equals(p.hive())) account++;
                    Evidence evidence = switch (random.nextInt(3)) { case 0 -> Evidence.SUCCEEDED; case 1 -> Evidence.FAILED_WITHOUT_EFFECT; default -> Evidence.UNKNOWN; };
                    Result result = data.settleSpend(p.transaction(), evidence);
                    int wanted = evidence == Evidence.SUCCEEDED ? 1 : evidence == Evidence.FAILED_WITHOUT_EFFECT ? 2 : 0;
                    Result expected = wanted == 0 ? Result.DEFER : e.state() == wanted ? Result.ALREADY_APPLIED : e.state() == 0 ? Result.APPLIED : Result.CONFLICT;
                    check(result == expected, "settle step " + step);
                    if (expected == Result.APPLIED) {
                        held[account] -= p.cost(); if (wanted == 2) available[account] += p.cost();
                        operations.set(i, new Entry(p,wanted));
                    }
                }
                for (int i = 0; i < h.length; i++)
                    check(data.available(h[i]) == available[i] && data.held(h[i]) == held[i], "balance step " + step);
                if (step % 500 == 499) { data.save(f.toFile()); data = HiveEconomyData.openExisting(f); }
            }
            data.save(f.toFile()); HiveEconomyData reloaded = HiveEconomyData.openExisting(f);
            for (Entry e : operations) {
                var actual = reloaded.spend(e.plan().transaction());
                check(actual != null && actual.plan().equals(e.plan()) && actual.state().ordinal() == e.state(), "journal survives restart");
            }
            System.out.println("HiveSpendInvariantTest: PASS (6000 deterministic operations; fake NBT)");
        } finally {
            try (var paths = Files.walk(dir)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (IOException e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
