import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.block.entity.NervePillarBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;

public final class PillarEconomyTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    static PulsingHeartBlockEntity heart(ServerLevel level, BlockPos pos) throws Exception {
        var h = new PulsingHeartBlockEntity(pos); level.testBlockEntities.put(pos, h);
        level.testStates.put(pos, ModBlocks.PULSING_HEART.get().defaultBlockState());
        check(HiveHeartExperiment.activate(level, pos).startsWith("OK "), "heart"); return h;
    }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("pillar-economy-");
        try {
            var level = new ServerLevel(new MinecraftServer(root), "overworld");
            var h = heart(level, new BlockPos(0,64,0)); var other = heart(level, new BlockPos(80,64,0));
            var data = HiveEconomyStore.attachExisting(level); UUID hive = h.economicHiveId();
            check(data.credit(hive, 400), "fund"); var pos = new BlockPos(10,65,0);
            HeartOrganEconomyTest.site(level,pos);
            var ticket = HeartOrganEconomy.begin(level, h, pos, HeartOrganEconomy.Kind.PILLAR);
            check(ticket != null && data.available(hive) == 450 && data.held(hive) == 100, "price 100");
            var disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            var plan = disk.spend(ticket.tx()).plan();
            check(plan.action() == HiveSpendJournal.Action.HEART_PILLAR_SUPPORTED && plan.targetPosition() == pos.asLong()
                    && plan.targetInstance().equals(ticket.instance()), "plan durable before placement");
            check(!HeartOrganEconomy.settle(level, pos, ticket, true, false), "cannot commit absent block");
            check(HeartOrganEconomy.start(level,h,pos,ticket), "start first pillar");
            var pillar = new NervePillarBlockEntity(); level.testBlockEntities.put(pos, pillar);
            level.testStates.put(pos, ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(!HeartOrganEconomy.bindPlaced(level, other, pos, ticket), "other hive denied");
            check(HeartOrganEconomy.bindPlaced(level, h, pos, ticket), "bind planned identity");
            check(pillar.economicInstanceId().equals(ticket.instance()) && PillarEconomy.binding(level, pos) != null, "physical/index match");
            check(HeartOrganEconomy.settle(level, pos, ticket, true, false) && data.available(hive) == 450, "commit");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(ticket.tx()).state() == HiveSpendJournal.State.COMMITTED
                    && disk.block(pos.asLong()).instance().equals(ticket.instance()), "index and commit durable");
            PillarEconomy.removed(level, pos); level.testStates.put(pos, new BlockState()); level.testBlockEntities.remove(pos);
            check(data.block(pos.asLong()) == null, "matched removal");
            var second = HeartOrganEconomy.begin(level, h, pos, HeartOrganEconomy.Kind.PILLAR);
            check(second != null, "new instance ticket");
            check(HeartOrganEconomy.start(level,h,pos,second), "start second pillar");
            var replacement = new NervePillarBlockEntity(); level.testBlockEntities.put(pos, replacement);
            level.testStates.put(pos, ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(HeartOrganEconomy.bindPlaced(level, h, pos, second), "new pillar");
            check(HeartOrganEconomy.settle(level, pos, second, true, false), "commit new pillar");
            level.testBlockEntities.put(pos, pillar); PillarEconomy.removed(level, pos); level.testBlockEntities.put(pos, replacement);
            check(PillarEconomy.binding(level, pos) != null, "delayed old removal does not delete new identity");
            var uncertainPos = new BlockPos(20,65,0); HeartOrganEconomyTest.site(level,uncertainPos); var uncertain = HeartOrganEconomy.begin(level, h, uncertainPos, HeartOrganEconomy.Kind.PILLAR);
            check(uncertain != null, "third hold");
            // Model block rollback alone; no proof that placement callbacks had no side effects.
            check(!HeartOrganEconomy.settle(level, uncertainPos, uncertain, false, true, false), "block rollback alone cannot refund pillar");
            check(data.held(hive) == 100 && HeartOrganEconomy.begin(level, h, new BlockPos(21,65,0), HeartOrganEconomy.Kind.PILLAR) == null,
                    "uncertain pillar blocks retries throughout hive");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(uncertain.tx()).state() == HiveSpendJournal.State.HELD
                    && disk.hasPendingSpend(hive, HiveSpendJournal.Action.HEART_PILLAR_SUPPORTED), "uncertain hold persists");
            check(data.credit(other.economicHiveId(), 100), "fund other");
            HeartOrganEconomyTest.site(level,new BlockPos(30,65,0));
            var untouched = HeartOrganEconomy.begin(level, other, new BlockPos(30,65,0), HeartOrganEconomy.Kind.PILLAR);
            check(untouched != null && HeartOrganEconomy.settle(level, new BlockPos(30,65,0), untouched, false, true, true),
                    "only confirmed pre-placement failure may refund");
            check(data.available(other.economicHiveId()) == 250, "no-placement refund");
            System.out.println("PillarEconomyTest: PASS (stubbed world, fake NBT; no real placement callbacks)");
        } finally {
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
