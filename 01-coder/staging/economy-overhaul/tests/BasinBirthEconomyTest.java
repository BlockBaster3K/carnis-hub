import com.carnis.mod.block.entity.StomachPoolBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;

public final class BasinBirthEconomyTest {
    static void check(boolean value, String message) { if (!value) throw new AssertionError(message); }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("basin-birth-");
        try {
            var level = new ServerLevel(new MinecraftServer(root), "overworld");
            Mob builder = new Mob(); UUID seed = UUID.randomUUID();
            check(HiveFocusGame.infect(level, seed, builder, new BlockPos(0,64,0)), "starter");
            var data = HiveEconomyStore.attachExisting(level); UUID hive = data.starter(seed).plan().hive();
            check(data.credit(hive, 1000), "funds");
            var a = new BlockPos(5,64,0); var b = new BlockPos(12,64,0); var maw = new BlockPos(20,64,0);
            level.testStates.put(a.offset(1,0,0), ModBlocks.ACID_FLESH.get().defaultBlockState());
            level.testStates.put(b.offset(1,0,0), ModBlocks.ACID_FLESH.get().defaultBlockState());
            check(BasinEconomy.registerFromMember(level, a, builder) && BasinEconomy.registerFromMember(level, b, builder), "basins");
            level.testBlockEntities.put(maw, new StomachPoolBlockEntity());
            check(BasinEconomy.registerPhysicalFromMember(level, maw, builder), "physical source");
            Mob child = new Mob(); var act = HiveSpendJournal.Action.BASIN_FLESHBORN;
            check(BasinEconomy.begin(level, maw, act, child) == null, "pool not a fluid source");
            check(BasinEconomy.begin(level, maw, HiveSpendJournal.Action.MAW_LARVA, child) == null, "ordinary pool is not maw");
            level.testStates.put(maw, ModBlocks.ABYSSAL_MAW.get().defaultBlockState());
            long initial = data.available(hive);
            var ticket = BasinEconomy.begin(level, a, act, child);
            check(ticket != null && data.available(hive) == initial - 40 && data.held(hive) == 40, "priced hold");
            var disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            var plan = disk.spend(child.getUUID());
            check(plan != null && plan.state() == HiveSpendJournal.State.HELD && plan.plan().hive().equals(hive)
                    && plan.plan().targetPosition() == a.asLong()
                    && plan.plan().targetInstance().equals(BasinEconomy.binding(level, a).instance())
                    && disk.entity(child.getUUID()) == null && disk.hasPendingSpend(hive, act), "source and child UUID persisted before binding");
            var wrongWorld = new ServerLevel(level.getServer(), "other_dimension");
            check(!BasinEconomy.spawn(wrongWorld, ticket, child) && data.held(hive) == 40, "ticket cannot cross worlds");
            Mob impostor = new Mob(); impostor.uuid = child.uuid;
            check(!BasinEconomy.spawn(level, ticket, impostor) && data.held(hive) == 40 && level.testSpawns == 0, "same UUID object substitution denied");
            check(BasinEconomy.begin(level, b, act, new Mob()) == null, "same type pending in another basin");
            check(BasinEconomy.spawn(level, ticket, child) && hive.equals(HiveFocusGame.memberHive(level, child)), "bound spawn");
            check(!BasinEconomy.spawn(level, ticket, child) && data.held(hive) == 0 && data.available(hive) == initial-40, "no replay");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(child.getUUID()).state() == HiveSpendJournal.State.COMMITTED, "commit persisted");
            Mob rejected = new Mob(); ticket = BasinEconomy.begin(level, a, act, rejected); level.testSpawn = false;
            check(ticket != null && !BasinEconomy.spawn(level, ticket, rejected), "insertion refused");
            check(data.held(hive) == 0 && data.entity(rejected.getUUID()) == null && data.available(hive) == initial-40, "refund and unbind");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(rejected.getUUID()).state() == HiveSpendJournal.State.REFUNDED && disk.entity(rejected.getUUID()) == null, "refund persisted");
            level.testSpawn = true; Mob moved = new Mob(); ticket = BasinEconomy.begin(level, a, act, moved);
            level.testUnloaded.add(a.offset(1,0,0));
            check(!BasinEconomy.spawn(level, ticket, moved) && data.held(hive) == 0, "source became unavailable before action: refunded");
            level.testUnloaded.clear();
            Mob changed = new Mob(); ticket = BasinEconomy.begin(level, maw, HiveSpendJournal.Action.MAW_LARVA, changed);
            check(ticket != null, "maw hold"); level.testStates.put(maw, ModBlocks.STOMACH_POOL.get().defaultBlockState());
            check(!BasinEconomy.spawn(level, ticket, changed) && data.held(hive) == 0, "changed source type refunded before action");
            level.testStates.put(maw, ModBlocks.ABYSSAL_MAW.get().defaultBlockState());
            Mob larva = new Mob(); ticket = BasinEconomy.begin(level, maw, HiveSpendJournal.Action.MAW_LARVA, larva);
            check(ticket != null && BasinEconomy.spawn(level, ticket, larva) && data.available(hive) == initial-120, "maw larva costs 80");
            Mob thrown = new Mob(); ticket = BasinEconomy.begin(level, a, HiveSpendJournal.Action.BASIN_SKYSTALKER, thrown);
            level.testSpawnThrowsAfter = true;
            try { BasinEconomy.spawn(level, ticket, thrown); throw new AssertionError("exception hidden"); }
            catch (IllegalStateException expected) { }
            level.testSpawnThrowsAfter = false;
            check(level.testPopulation.contains(thrown) && data.held(hive) == 80 && hive.equals(HiveFocusGame.memberHive(level, thrown)), "exception after insertion keeps hold");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(thrown.getUUID()).state() == HiveSpendJournal.State.HELD
                    && disk.hasPendingSpend(hive, HiveSpendJournal.Action.BASIN_SKYSTALKER), "pending survives reload");
            check(BasinEconomy.begin(level, b, HiveSpendJournal.Action.BASIN_SKYSTALKER, new Mob()) == null, "pending blocks same type hive-wide");
            Mob mismatch = new Mob(); ticket = BasinEconomy.begin(level, b, act, mismatch);
            check(ticket != null, "another type allowed at another source");
            mismatch.uuid = UUID.randomUUID();
            check(!BasinEconomy.spawn(level, ticket, mismatch) && data.held(hive) == 120, "mutated child UUID retains hold");
            var bytes = Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat"));
            NbtIo.failWrites = true;
            try {
                check(BasinEconomy.begin(level, maw, HiveSpendJournal.Action.MAW_LARVA, new Mob()) == null, "failed journal prevents action");
            } finally { NbtIo.failWrites = false; }
            check(data.isWriteFailed() && java.util.Arrays.equals(bytes, Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat"))), "failed write quarantines");
            var otherRoot = root.resolve("settle-failure"); Files.createDirectories(otherRoot);
            var other = new ServerLevel(new MinecraftServer(otherRoot), "overworld");
            UUID seed2 = UUID.randomUUID(); Mob builder2 = new Mob();
            check(HiveFocusGame.infect(other, seed2, builder2, new BlockPos(0,64,0)), "second world starter");
            var data2 = HiveEconomyStore.attachExisting(other); UUID hive2 = data2.starter(seed2).plan().hive();
            check(data2.credit(hive2, 200), "second world funds");
            other.testStates.put(a.offset(1,0,0), ModBlocks.ACID_FLESH.get().defaultBlockState());
            check(BasinEconomy.registerFromMember(other, a, builder2), "second basin");
            Mob born = new Mob(); var t2 = BasinEconomy.begin(other, a, act, born);
            check(t2 != null, "second hold"); NbtIo.failWrites = true;
            try { BasinEconomy.spawn(other, t2, born); throw new AssertionError("settlement write failure hidden"); }
            catch (IllegalStateException expected) { }
            finally { NbtIo.failWrites = false; }
            disk = HiveEconomyData.openExisting(otherRoot.resolve("data/carnis_hive_economy_v6.dat"));
            check(other.testPopulation.contains(born) && data2.isWriteFailed()
                    && disk.spend(born.getUUID()).state() == HiveSpendJournal.State.HELD, "failed settle write leaves durable pending despite insertion");
            System.out.println("BasinBirthEconomyTest: PASS (fake NBT, stub world; no crash atomicity)");
        } finally {
            NbtIo.failWrites = false;
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
