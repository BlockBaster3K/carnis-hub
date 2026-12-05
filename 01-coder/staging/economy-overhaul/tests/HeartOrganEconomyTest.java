import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.block.entity.StomachPoolBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;

public final class HeartOrganEconomyTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    static final class Eye implements EconomicEye {
        final HiveNodeIdentity id = HiveNodeIdentity.unboundBlock();
        public boolean economicEyeRemoved() { return false; }
        public boolean economicIdentityValid() { return id.isValid(); }
        public UUID economicHiveId() { return id.hive(); }
        public UUID economicInstanceId() { return id.instance(); }
        public boolean bindEconomicIdentity(UUID hive, UUID instance) { return id.bind(hive, instance); }
    }
    static PulsingHeartBlockEntity heart(ServerLevel level, BlockPos pos) throws Exception {
        var heart = new PulsingHeartBlockEntity(pos);
        level.testStates.put(pos, ModBlocks.PULSING_HEART.get().defaultBlockState());
        level.testBlockEntities.put(pos, heart);
        check(HiveHeartExperiment.activate(level, pos).startsWith("OK "), "bind heart");
        return heart;
    }
    static void site(ServerLevel level, BlockPos target) {
        level.testStates.put(target.below(), ModBlocks.LIVING_FLESH.get().defaultBlockState());
        level.testBlockEntities.put(target.below(), new com.carnis.mod.block.entity.FleshTransitionBlockEntity());
    }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("heart-organ-");
        try {
            var level = new ServerLevel(new MinecraftServer(root), "overworld");
            var heart = heart(level, new BlockPos(0,64,0));
            var other = heart(level, new BlockPos(60,64,0));
            var data = HiveEconomyStore.attachExisting(level);
            UUID hive = heart.economicHiveId();
            check(data.credit(hive, 250), "additional funds");
            var eyePos = new BlockPos(10,65,0);
            site(level,eyePos);
            var eyeTicket = HeartOrganEconomy.begin(level, heart, eyePos, HeartOrganEconomy.Kind.EYE);
            check(eyeTicket != null && data.available(hive) == 350 && data.held(hive) == 50, "eye hold");
            var disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            var plan = disk.spend(eyeTicket.tx()).plan();
            check(plan.action() == HiveSpendJournal.Action.HEART_EYE_SUPPORTED && plan.targetPosition() == eyePos.asLong()
                    && plan.targetInstance().equals(eyeTicket.instance()), "eye plan persisted before placement");
            check(HeartOrganEconomy.begin(level, other, eyePos, HeartOrganEconomy.Kind.POOL) == null, "same target conflict between hives");
            check(!HeartOrganEconomy.settle(level, eyePos, eyeTicket, true, false), "no early success");
            check(HeartOrganEconomy.start(level,heart,eyePos,eyeTicket), "start eye");
            var eye = new Eye(); level.testStates.put(eyePos, ModBlocks.HIVE_EYE.get().defaultBlockState());
            level.testBlockEntities.put(eyePos, eye);
            check(!HeartOrganEconomy.bindPlaced(level, other, eyePos, eyeTicket), "foreign heart denied");
            check(HeartOrganEconomy.bindPlaced(level, heart, eyePos, eyeTicket), "bind eye with planned UUID");
            check(eye.economicInstanceId().equals(eyeTicket.instance()), "planned eye instance");
            check(HeartOrganEconomy.settle(level, eyePos, eyeTicket, true, false), "eye committed");
            check(data.available(hive) == 350 && data.held(hive) == 0, "charged exactly once");
            check(!HeartOrganEconomy.settle(level, eyePos, eyeTicket, true, false), "settlement not repeatable");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(eyeTicket.tx()).state() == HiveSpendJournal.State.COMMITTED
                    && disk.block(eyePos.asLong()).instance().equals(eyeTicket.instance()), "success snapshot persisted");

            var poolPos = new BlockPos(20,65,0);
            site(level,poolPos);
            var pool = HeartOrganEconomy.begin(level, heart, poolPos, HeartOrganEconomy.Kind.POOL);
            check(pool != null && data.held(hive) == 50, "pool hold");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(pool.tx()).plan().action() == HiveSpendJournal.Action.HEART_POOL_SUPPORTED, "pool distinguished after reload");
            check(!HeartOrganEconomy.settle(level, poolPos, pool, false, true), "rollback alone does not prove no callbacks");
            check(HeartOrganEconomy.settle(level, poolPos, pool, false, true, true) && data.available(hive) == 350,
                    "confirmed pre-placement failure refunded");
            var retry = HeartOrganEconomy.begin(level, heart, poolPos, HeartOrganEconomy.Kind.POOL);
            check(retry != null, "pool retry");
            check(HeartOrganEconomy.start(level,heart,poolPos,retry), "start pool");
            level.testStates.put(poolPos, ModBlocks.STOMACH_POOL.get().defaultBlockState());
            var physical = new StomachPoolBlockEntity(); level.testBlockEntities.put(poolPos, physical);
            check(HeartOrganEconomy.bindPlaced(level, heart, poolPos, retry) && physical.economicInstanceId().equals(retry.instance()), "bind pool");
            check(HeartOrganEconomy.settle(level, poolPos, retry, true, false) && data.available(hive) == 300, "pool committed only when bound");

            var unknownPos = new BlockPos(30,65,0);
            site(level,unknownPos);
            var pending = HeartOrganEconomy.begin(level, heart, unknownPos, HeartOrganEconomy.Kind.EYE);
            check(pending != null, "pending eye");
            level.testUnloaded.add(unknownPos);
            check(!HeartOrganEconomy.settle(level, unknownPos, pending, false, true), "unloaded cannot prove rollback");
            level.testUnloaded.clear();
            check(HeartOrganEconomy.begin(level, other, unknownPos, HeartOrganEconomy.Kind.EYE) == null, "pending target blocks retry");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(pending.tx()).state() == HiveSpendJournal.State.HELD, "unknown hold durable");
            check(HeartOrganEconomy.begin(level, heart, new BlockPos(32,65,0), HeartOrganEconomy.Kind.EYE) == null,
                    "pending organ kind blocks different position in same hive");
            check(HeartOrganEconomy.settle(level, unknownPos, pending, false, true, true), "test supplies verified same-tick pre-placement evidence");

            var rollbackPos = new BlockPos(35,65,0);
            site(level,rollbackPos);
            var rollbackTicket = HeartOrganEconomy.begin(level, heart, rollbackPos, HeartOrganEconomy.Kind.EYE);
            check(rollbackTicket != null, "eye rollback hold");
            check(HeartOrganEconomy.start(level,heart,rollbackPos,rollbackTicket), "start rollback attempt");
            level.testStates.put(rollbackPos, ModBlocks.HIVE_EYE.get().defaultBlockState());
            var rollbackEye = new Eye(); level.testBlockEntities.put(rollbackPos, rollbackEye);
            check(HeartOrganEconomy.bindPlaced(level, heart, rollbackPos, rollbackTicket), "bind before rollback");
            level.testStates.put(rollbackPos, new BlockState());
            check(!HeartOrganEconomy.settle(level, rollbackPos, rollbackTicket, false, true), "remaining identity blocks refund");
            EyeEconomy.removed(level, rollbackPos); level.testBlockEntities.remove(rollbackPos);
            check(!HeartOrganEconomy.settle(level, rollbackPos, rollbackTicket, false, true, false)
                    && data.spend(rollbackTicket.tx()).state() == HiveSpendJournal.State.HELD,
                    "block and index restored but removal callbacks can have side effects");

            var failurePos = new BlockPos(40,65,0); byte[] prior = Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat"));
            site(level,failurePos);
            NbtIo.failWrites = true;
            try { check(HeartOrganEconomy.begin(level, heart, failurePos, HeartOrganEconomy.Kind.POOL) == null, "failed write denies world action"); }
            finally { NbtIo.failWrites = false; }
            check(data.isWriteFailed() && level.getBlockState(failurePos).isAir()
                    && java.util.Arrays.equals(prior, Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat"))), "write failure quarantines without placement");
            System.out.println("HeartOrganEconomyTest: PASS (stubbed world, fake NBT; no game callbacks or chunk persistence)");
        } finally {
            NbtIo.failWrites = false;
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
