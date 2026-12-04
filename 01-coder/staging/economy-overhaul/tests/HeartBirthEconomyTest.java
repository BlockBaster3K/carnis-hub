import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;

public final class HeartBirthEconomyTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("heart-birth-");
        try {
            var level = new ServerLevel(new MinecraftServer(root), "overworld");
            var heartPos = new BlockPos(0,64,0); var heart = new PulsingHeartBlockEntity(heartPos);
            level.testStates.put(heartPos, ModBlocks.PULSING_HEART.get().defaultBlockState());
            level.testBlockEntities.put(heartPos, heart);
            check(HiveHeartExperiment.activate(level, heartPos).startsWith("OK "), "heart");
            var data = HiveEconomyStore.attachExisting(level); UUID hive = heart.economicHiveId();
            var larvaPos = new BlockPos(1,65,0); Mob larva = new Mob();
            AtomicBoolean called = new AtomicBoolean();
            var out = HeartBirthEconomy.spawn(level, heart, larvaPos, larva, HiveSpendJournal.Action.HEART_LARVA, 80,
                    () -> { called.set(true); return HeartBirthEconomy.Outcome.SPAWNED; });
            check(out == HeartBirthEconomy.Outcome.REJECTED && !called.get() && data.available(hive) == 150, "reserve protected");
            check(data.credit(hive, 200), "fund hive");
            Mob created = new Mob();
            out = HeartBirthEconomy.spawn(level, heart, larvaPos, created, HiveSpendJournal.Action.HEART_LARVA, 33, () -> {
                var entry = data.spendEntries().stream().filter(e -> created.getUUID().equals(e.plan().targetInstance())).findFirst().orElseThrow();
                try {
                    var disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
                    check(disk.spend(entry.plan().transaction()).state() == HiveSpendJournal.State.HELD
                            && disk.spend(entry.plan().transaction()).plan().cost() == 33
                            && disk.spend(entry.plan().transaction()).plan().targetPosition() == larvaPos.asLong(), "durable plan before insertion");
                } catch (Exception e) { throw new RuntimeException(e); }
                check(hive.equals(HiveFocusGame.memberHive(level, created)), "identity bound before insertion");
                return level.addFreshEntity(created) ? HeartBirthEconomy.Outcome.SPAWNED : HeartBirthEconomy.Outcome.REJECTED;
            });
            check(out == HeartBirthEconomy.Outcome.SPAWNED && data.available(hive) == 317 && data.held(hive) == 0, "configured cost and commit");
            Mob rejected = new Mob(); level.testSpawn = false;
            out = HeartBirthEconomy.spawn(level, heart, larvaPos, rejected, HiveSpendJournal.Action.HEART_LARVA, 80,
                    () -> level.addFreshEntity(rejected) ? HeartBirthEconomy.Outcome.SPAWNED : HeartBirthEconomy.Outcome.REJECTED);
            check(out == HeartBirthEconomy.Outcome.REJECTED && data.available(hive) == 317 && data.entity(rejected.getUUID()) == null, "cancelled spawn refunded and unbound");
            called.set(false);
            out = HeartBirthEconomy.spawn(level, heart, larvaPos, new Mob(), HiveSpendJournal.Action.HEART_LARVA, 1001,
                    () -> { called.set(true); return HeartBirthEconomy.Outcome.SPAWNED; });
            check(out == HeartBirthEconomy.Outcome.REJECTED && !called.get(), "invalid config value denied");
            var forged = new HiveSpendJournal.Plan(UUID.randomUUID(), hive, HiveSpendJournal.Action.HEART_LARVA, 1001);
            check(data.beginSpend(forged) == HiveSpendJournal.Result.CONFLICT, "journal itself enforces config range");
            out = HeartBirthEconomy.spawn(level, heart, larvaPos, new Mob(), HiveSpendJournal.Action.SENTINEL, 1,
                    () -> { called.set(true); return HeartBirthEconomy.Outcome.SPAWNED; });
            check(out == HeartBirthEconomy.Outcome.REJECTED && !called.get(), "sentinel discount denied");
            var sentinelPos = new BlockPos(5,64,0); Mob sentinel = new Mob();
            out = HeartBirthEconomy.spawn(level, heart, sentinelPos, sentinel, HiveSpendJournal.Action.SENTINEL, 120,
                    () -> HeartBirthEconomy.Outcome.UNCERTAIN);
            check(out == HeartBirthEconomy.Outcome.UNCERTAIN && data.held(hive) == 120 && hive.equals(HiveFocusGame.memberHive(level, sentinel)), "uncertain rollback retains hold and index");
            var pending = data.spendEntries().stream().filter(e -> sentinel.getUUID().equals(e.plan().targetInstance())).findFirst().orElseThrow();
            var disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(pending.plan().transaction()).state() == HiveSpendJournal.State.HELD
                    && disk.spend(pending.plan().transaction()).plan().targetPosition() == sentinelPos.asLong()
                    && disk.hasPendingSpend(hive, HiveSpendJournal.Action.SENTINEL), "pending sentinel and hive-wide guard survive reload");
            called.set(false);
            out = HeartBirthEconomy.spawn(level, heart, sentinelPos, new Mob(), HiveSpendJournal.Action.SENTINEL, 120,
                    () -> { called.set(true); return HeartBirthEconomy.Outcome.SPAWNED; });
            check(out == HeartBirthEconomy.Outcome.REJECTED && !called.get(), "pending position blocks another attempt");
            out = HeartBirthEconomy.spawn(level, heart, new BlockPos(6,64,0), new Mob(), HiveSpendJournal.Action.SENTINEL, 120,
                    () -> { called.set(true); return HeartBirthEconomy.Outcome.SPAWNED; });
            check(out == HeartBirthEconomy.Outcome.REJECTED && !called.get(), "unresolved sentinel blocks different position in hive");
            var otherPos = new BlockPos(60,64,0); var other = new PulsingHeartBlockEntity(otherPos);
            level.testStates.put(otherPos, ModBlocks.PULSING_HEART.get().defaultBlockState()); level.testBlockEntities.put(otherPos, other);
            check(HiveHeartExperiment.activate(level, otherPos).startsWith("OK "), "second heart");
            out = HeartBirthEconomy.spawn(level, other, new BlockPos(65,64,0), new Mob(), HiveSpendJournal.Action.SENTINEL, 120,
                    () -> HeartBirthEconomy.Outcome.SPAWNED);
            check(out == HeartBirthEconomy.Outcome.SPAWNED && data.available(other.economicHiveId()) == 30, "sentinel can use emergency reserve");
            var exceptionPos = new BlockPos(10,65,0); Mob thrown = new Mob(); level.testSpawn = true;
            try {
                HeartBirthEconomy.spawn(level, heart, exceptionPos, thrown, HiveSpendJournal.Action.HEART_LARVA, 80,
                        () -> { check(level.addFreshEntity(thrown), "simulated insertion before exception"); throw new IllegalStateException("injected spawn failure"); });
                throw new AssertionError("exception hidden");
            } catch (IllegalStateException expected) { }
            check(data.held(hive) == 200 && hive.equals(HiveFocusGame.memberHive(level, thrown)), "exception after insertion retains hold");
            check(data.credit(other.economicHiveId(), 100), "fund second hive for failure injection");
            var before = Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat"));
            called.set(false); NbtIo.failWrites = true;
            try {
                out = HeartBirthEconomy.spawn(level, other, new BlockPos(20,65,0), new Mob(), HiveSpendJournal.Action.HEART_LARVA, 1,
                        () -> { called.set(true); return HeartBirthEconomy.Outcome.SPAWNED; });
                check(out == HeartBirthEconomy.Outcome.REJECTED && !called.get(), "failed journal write prevents action");
            } finally { NbtIo.failWrites = false; }
            check(data.isWriteFailed() && java.util.Arrays.equals(before, Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat"))), "quarantined after failed write");
            System.out.println("HeartBirthEconomyTest: PASS (stubbed world, fake NBT; supplied callback outcomes)");
        } finally {
            NbtIo.failWrites = false;
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
