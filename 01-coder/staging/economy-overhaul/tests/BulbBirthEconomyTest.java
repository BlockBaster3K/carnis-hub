import com.carnis.mod.block.entity.FleshBulbBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.UUID;

public final class BulbBirthEconomyTest {
    static void check(boolean v, String message) { if (!v) throw new AssertionError(message); }
    static final class World extends ServerLevel {
        final Path root; HiveEconomyData data; UUID hive, observedTx, observedBulb;
        int removals, insertionCalls, rejectAt; boolean failWriteOnInsert, throwAfterInsert;
        World(Path root) { super(new MinecraftServer(root), "overworld"); this.root = root; }
        @Override public boolean removeBlock(BlockPos pos, boolean moving) {
            removals++;
            try {
                var disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
                var entries = disk.spendEntries().stream().filter(e -> e.plan().action() == HiveSpendJournal.Action.BULB_BIRTH
                        && e.state() == HiveSpendJournal.State.HELD).toList();
                check(entries.size() == 1, "durable hold before removal");
                var p = entries.get(0).plan(); observedTx = p.transaction(); observedBulb = p.targetInstance();
                check(p.hive().equals(hive) && p.targetPosition() == pos.asLong(), "disk source plan");
            } catch (Exception e) { throw new RuntimeException(e); }
            boolean success = super.removeBlock(pos, moving);
            if (success) testBlockEntities.remove(pos);
            return success;
        }
        @Override public boolean addFreshEntity(Entity child) {
            check(child.getUUID().equals(BulbBirthEconomy.childId(observedTx, insertionCalls)), "planned child UUID");
            check(hive.equals(HiveFocusGame.memberHive(this, (Mob)child)), "child bound before insertion");
            insertionCalls++;
            if (insertionCalls == rejectAt) return false;
            boolean inserted = super.addFreshEntity(child);
            if (failWriteOnInsert) NbtIo.failWrites = true;
            if (throwAfterInsert) throw new IllegalStateException("injected after insertion");
            return inserted;
        }
    }
    record Fixture(World world, HiveEconomyData data, UUID hive, BlockPos pos, FleshBulbBlockEntity bulb, UUID instance) { }
    static Fixture fixture(Path root) throws Exception {
        Files.createDirectories(root); var w = new World(root); Mob member = new Mob(); UUID seed = UUID.randomUUID();
        check(HiveFocusGame.infect(w, seed, member, new BlockPos(0,64,0)), "new focus");
        var data = HiveEconomyStore.attachExisting(w); UUID hive = data.starter(seed).plan().hive();
        w.data = data; w.hive = hive;
        var pos = new BlockPos(8,64,0); var bulb = new FleshBulbBlockEntity(); UUID instance = UUID.randomUUID();
        w.testStates.put(pos, ModBlocks.FLESH_BULB.get().defaultBlockState()); w.testBlockEntities.put(pos, bulb);
        check(data.bindBlock(pos.asLong(), instance, hive, HiveOwnership.BlockKind.ORGAN) && bulb.bindEconomicIdentity(hive, instance), "bulb setup");
        return new Fixture(w, data, hive, pos, bulb, instance);
    }
    static HiveSpendJournal.Entry persisted(Fixture f) throws Exception {
        var disk = HiveEconomyData.openExisting(f.world.root.resolve("data/carnis_hive_economy_v6.dat"));
        return disk.spend(f.world.observedTx);
    }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("bulb-birth-");
        try {
            var f = fixture(root.resolve("success")); var a = new Mob(); var b = new Mob();
            check(BulbBirthEconomy.hatch(f.world, f.pos, f.bulb, List.of(a,b)) == BulbBirthEconomy.Outcome.HATCHED, "two children");
            check(f.data.available(f.hive) == 100 && f.data.held(f.hive) == 0 && f.world.testSpawns == 2, "two children cost 50");
            var journal = persisted(f);
            check(journal.state() == HiveSpendJournal.State.COMMITTED && journal.plan().cost() == 50
                    && journal.plan().targetInstance().equals(f.instance), "committed source and count persisted");
            check(a.getUUID().equals(BulbBirthEconomy.childId(journal.plan().transaction(),0))
                    && b.getUUID().equals(BulbBirthEconomy.childId(journal.plan().transaction(),1)), "children recoverable from tx");
            var disk = HiveEconomyData.openExisting(f.world.root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.hasConsumedBulb(f.instance) && disk.block(f.pos.asLong()) == null, "durable consumed bulb tombstone");
            var damaged = disk.save(new net.minecraft.nbt.CompoundTag());
            var spends = damaged.getList("Spends", 10);
            for (int i = 0; i < spends.size(); i++) if (journal.plan().transaction().equals(spends.getCompound(i).getUUID("Tx")))
                spends.getCompound(i).putLong("Cost", 26);
            var damagedDisk = new net.minecraft.nbt.CompoundTag(); damagedDisk.put("data", damaged);
            Path bad = root.resolve("bad-bulb-price.dat"); NbtIo.writeCompressed(damagedDisk, bad.toFile());
            try { HiveEconomyData.openExisting(bad); throw new AssertionError("invalid bulb count accepted on load"); }
            catch (java.io.IOException expected) { }
            // Simulate the old chunk and matching ownership record being restored after a partial save.
            f.world.testStates.put(f.pos, ModBlocks.FLESH_BULB.get().defaultBlockState()); f.world.testBlockEntities.put(f.pos, f.bulb);
            check(f.data.bindBlock(f.pos.asLong(), f.instance, f.hive, HiveOwnership.BlockKind.ORGAN), "restore old registry");
            check(BulbBirthEconomy.hatch(f.world, f.pos, f.bulb, List.of(new Mob())) == BulbBirthEconomy.Outcome.BLOCKED
                    && f.world.removals == 1, "completed bulb cannot hatch twice");
            var forged = new HiveSpendJournal.Plan(UUID.randomUUID(), f.hive, HiveSpendJournal.Action.BULB_BIRTH, 25, f.pos.asLong(), f.instance);
            check(f.data.beginSpend(forged) == HiveSpendJournal.Result.CONFLICT, "journal guards consumed instance too");
            var discount = new HiveSpendJournal.Plan(UUID.randomUUID(), f.hive, HiveSpendJournal.Action.BULB_BIRTH, 26, f.pos.asLong(), UUID.randomUUID());
            check(f.data.beginSpend(discount) == HiveSpendJournal.Result.CONFLICT, "no invalid count price");
            var poor = fixture(root.resolve("poor")); UUID tx = UUID.randomUUID();
            check(poor.data.tryReserve(poor.hive, tx, 145, TreasuryLedger.Priority.GROWTH) && poor.data.commit(tx), "reduce funds");
            check(BulbBirthEconomy.hatch(poor.world, poor.pos, poor.bulb, List.of(new Mob())) == BulbBirthEconomy.Outcome.BLOCKED
                    && poor.world.removals == 0 && poor.data.available(poor.hive) == 5, "no funds leaves bulb intact");
            check(poor.data.credit(poor.hive,25), "raise funds");
            check(BulbBirthEconomy.hatch(poor.world, poor.pos, poor.bulb, List.of(new Mob(),new Mob())) == BulbBirthEconomy.Outcome.HATCHED
                    && poor.world.testSpawns == 1 && poor.data.available(poor.hive) == 5 && persisted(poor).plan().cost() == 25, "only affordable child born");
            var failed = fixture(root.resolve("removal")); failed.world.testRemoveSucceeds = false;
            check(BulbBirthEconomy.hatch(failed.world, failed.pos, failed.bulb, List.of(new Mob(),new Mob())) == BulbBirthEconomy.Outcome.UNCERTAIN
                    && failed.data.held(failed.hive) == 50 && failed.world.testSpawns == 0, "attempted removal holds even if false");
            check(persisted(failed).state() == HiveSpendJournal.State.HELD, "failed removal durable");
            var pos2 = new BlockPos(12,64,0); var bulb2 = new FleshBulbBlockEntity(); UUID id2 = UUID.randomUUID();
            failed.world.testStates.put(pos2, ModBlocks.FLESH_BULB.get().defaultBlockState()); failed.world.testBlockEntities.put(pos2, bulb2);
            check(failed.data.bindBlock(pos2.asLong(), id2, failed.hive, HiveOwnership.BlockKind.ORGAN) && bulb2.bindEconomicIdentity(failed.hive,id2), "second bulb");
            check(BulbBirthEconomy.hatch(failed.world, pos2, bulb2, List.of(new Mob())) == BulbBirthEconomy.Outcome.BLOCKED
                    && failed.world.removals == 1, "pending hatch blocks same hive elsewhere");
            var partial = fixture(root.resolve("partial")); partial.world.rejectAt = 2;
            Mob first = new Mob(), second = new Mob();
            check(BulbBirthEconomy.hatch(partial.world, partial.pos, partial.bulb, List.of(first,second)) == BulbBirthEconomy.Outcome.UNCERTAIN
                    && partial.world.testSpawns == 1 && partial.data.held(partial.hive) == 50
                    && partial.data.entity(second.getUUID()) == null && partial.data.entity(first.getUUID()) != null, "partial insertion keeps full hold, unbinds refused child");
            check(persisted(partial).state() == HiveSpendJournal.State.HELD, "partial pending durable");
            var thrown = fixture(root.resolve("exception")); thrown.world.throwAfterInsert = true;
            try { BulbBirthEconomy.hatch(thrown.world, thrown.pos, thrown.bulb, List.of(new Mob())); throw new AssertionError("exception hidden"); }
            catch (IllegalStateException expected) { }
            check(thrown.world.testSpawns == 1 && thrown.data.held(thrown.hive) == 25 && persisted(thrown).state() == HiveSpendJournal.State.HELD, "exception after insertion held");
            var io = fixture(root.resolve("prepare")); NbtIo.failWrites = true;
            try { check(BulbBirthEconomy.hatch(io.world, io.pos, io.bulb, List.of(new Mob())) == BulbBirthEconomy.Outcome.BLOCKED
                    && io.world.removals == 0 && io.data.isWriteFailed(), "prepare write failure prevents effects"); }
            finally { NbtIo.failWrites = false; }
            var settle = fixture(root.resolve("settle")); settle.world.failWriteOnInsert = true;
            try { BulbBirthEconomy.hatch(settle.world, settle.pos, settle.bulb, List.of(new Mob())); throw new AssertionError("settle failure hidden"); }
            catch (IllegalStateException expected) { }
            finally { NbtIo.failWrites = false; }
            check(settle.data.isWriteFailed() && settle.world.testSpawns == 1 && persisted(settle).state() == HiveSpendJournal.State.HELD, "settle write failure leaves disk pending");
            System.out.println("BulbBirthEconomyTest: PASS (fake NBT and stub callbacks; no Forge/crash proof)");
        } finally {
            NbtIo.failWrites = false;
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
