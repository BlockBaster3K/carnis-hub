import com.carnis.mod.economy.HiveEconomyData;
import com.carnis.mod.economy.HiveSpendJournal;
import com.carnis.mod.economy.HiveSpendJournal.Action;
import com.carnis.mod.economy.HiveSpendJournal.Evidence;
import com.carnis.mod.economy.HiveSpendJournal.Result;
import com.carnis.mod.economy.TreasuryLedger;
import java.nio.file.Files;
import java.nio.file.Path;
import java.io.IOException;
import java.util.UUID;
public final class HiveSpendJournalTest {
    static void check(boolean v, String s) { if (!v) throw new AssertionError(s); }
    static HiveSpendJournal.Plan plan(UUID hive, Action action) { return HiveSpendJournal.Plan.initialPrice(UUID.randomUUID(), hive, action); }
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("carnis-spends-");
        try {
            Path f = dir.resolve("economy.dat"); UUID hive = UUID.randomUUID(), other = UUID.randomUUID();
            HiveEconomyData seed = HiveEconomyData.emptyImage(); seed.createHive(hive,100); seed.credit(hive,140);
            seed.createHive(other,100); seed.credit(other,500); HiveEconomyData data = HiveEconomyData.bootstrapNew(f, seed);
            var forged = new HiveSpendJournal.Plan(UUID.randomUUID(), other, Action.AMALGAM, 1);
            check(data.beginSpend(forged) == Result.CONFLICT && data.available(other) == 500, "reject invented price");
            var larva = plan(hive, Action.LARVA);
            check(data.prepareSpendDurably(larva) == Result.NO_FUNDS && data.available(hive) == 140, "growth reserve");
            var defense = plan(hive, Action.REINFORCEMENT_HEAVY);
            check(data.prepareSpendDurably(defense) == Result.APPLIED, "emergency may use reserve");
            check(data.available(hive) == 105 && data.held(hive) == 35 && data.available(other) == 500, "isolated hold");
            check(!data.commit(defense.transaction()) && !data.refund(defense.transaction()), "generic path blocked");
            check(data.settleSpend(defense.transaction(), Evidence.UNKNOWN) == Result.DEFER, "unknown deferred");
            HiveEconomyData reopened = HiveEconomyData.openExisting(f);
            check(reopened.spend(defense.transaction()).state() == HiveSpendJournal.State.HELD, "hold persisted");
            check(reopened.settleSpend(defense.transaction(), Evidence.FAILED_WITHOUT_EFFECT) == Result.APPLIED, "refund failed spawn");
            check(reopened.available(hive) == 140 && reopened.held(hive) == 0, "refund exact");
            check(reopened.settleSpend(defense.transaction(), Evidence.FAILED_WITHOUT_EFFECT) == Result.ALREADY_APPLIED, "refund replay");
            check(reopened.settleSpend(defense.transaction(), Evidence.SUCCEEDED) == Result.CONFLICT, "contradictory settlement");
            check(reopened.prepareSpendDurably(defense) == Result.CONFLICT, "finished tx cannot be reused");
            UUID original = UUID.randomUUID();
            var targeted = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), other, Action.UPGRADE_ORGAN, 12345L, original);
            check(reopened.prepareSpendDurably(targeted) == Result.APPLIED, "targeted prepare");
            var targetedDisk = HiveEconomyData.openExisting(f).spend(targeted.transaction());
            check(targetedDisk.plan().targetPosition() == 12345L && original.equals(targetedDisk.plan().targetInstance()), "target persisted");
            var damaged = reopened.save(new net.minecraft.nbt.CompoundTag());
            var entries = damaged.getList("Spends", 10);
            for (int i = 0; i < entries.size(); i++) {
                var t = entries.getCompound(i);
                if (targeted.transaction().equals(t.getUUID("Tx"))) t.remove("TargetInstance");
            }
            var diskTag = new net.minecraft.nbt.CompoundTag(); diskTag.put("data", damaged);
            Path bad = dir.resolve("bad-target.dat"); net.minecraft.nbt.NbtIo.writeCompressed(diskTag, bad.toFile());
            try { HiveEconomyData.openExisting(bad); throw new AssertionError("partial target accepted"); }
            catch (IOException expected) { }
            check(reopened.settleSpend(targeted.transaction(), Evidence.FAILED_WITHOUT_EFFECT) == Result.APPLIED, "targeted refund");
            var targetPos=new net.minecraft.core.BlockPos(8,64,0); var sourcePos=new net.minecraft.core.BlockPos(10,64,0);
            var sourcePlan=HiveSpendJournal.Plan.veinWithSource(UUID.randomUUID(),other,net.minecraft.core.Direction.NORTH,targetPos.asLong(),sourcePos.asLong(),UUID.randomUUID());
            check(reopened.prepareSpendDurably(sourcePlan)==Result.APPLIED, "source-aware hold");
            check(HiveEconomyData.openExisting(f).spend(sourcePlan.transaction()).plan().equals(sourcePlan), "source plan roundtrip");
            for (int mode=0;mode<5;mode++) {
                var content=reopened.save(new net.minecraft.nbt.CompoundTag());var list=content.getList("Spends",10);
                for(int i=0;i<list.size();i++) { var entry=list.getCompound(i); if (!sourcePlan.transaction().equals(entry.getUUID("Tx"))) continue;
                    if(mode==0)entry.remove("SourceInstance");
                    else if(mode==1)entry.remove("SourcePos");
                    else if(mode==2){entry.remove("SourceInstance");entry.remove("SourcePos");}
                    else if(mode==3)entry.putString("SourcePos","wrong type");
                    else entry.putLong("SourcePos",targetPos.asLong());
                }
                var wrapper=new net.minecraft.nbt.CompoundTag();wrapper.put("data",content);var badSource=dir.resolve("bad-source-"+mode+".dat");
                net.minecraft.nbt.NbtIo.writeCompressed(wrapper,badSource.toFile());
                try { HiveEconomyData.openExisting(badSource);throw new AssertionError("damaged source accepted mode="+mode); }
                catch(IOException expected) { }
            }
            check(reopened.settleSpend(sourcePlan.transaction(),Evidence.FAILED_WITHOUT_EFFECT)==Result.APPLIED,"source hold refund");
            var successful = plan(other, Action.AMALGAM);
            check(reopened.prepareSpendDurably(successful) == Result.APPLIED, "prepare action");
            check(reopened.settleSpend(successful.transaction(), Evidence.SUCCEEDED) == Result.APPLIED, "success costs funds");
            check(reopened.settleSpend(successful.transaction(), Evidence.SUCCEEDED) == Result.ALREADY_APPLIED, "success replay");
            check(reopened.available(other) == 300 && reopened.held(other) == 0, "charged once");
            check(!reopened.tryReserve(other, successful.transaction(), 1, TreasuryLedger.Priority.EMERGENCY), "tx blocked forever");
            reopened.save(f.toFile()); HiveEconomyData again = HiveEconomyData.openExisting(f);
            check(again.spend(defense.transaction()).state() == HiveSpendJournal.State.REFUNDED && again.available(hive) == 140, "refund persisted");
            check(again.spend(successful.transaction()).state() == HiveSpendJournal.State.COMMITTED && again.available(other) == 300, "commit persisted");
            check(again.settleSpend(successful.transaction(), Evidence.FAILED_WITHOUT_EFFECT) == Result.CONFLICT, "no refund after success");
            check(Action.INFECT_BLOCK.price() == 5 && Action.LARVA.price() == 80 && Action.FLESHBORN.price() == 40
                    && Action.SKYSTALKER.price() == 80 && Action.SENTINEL.price() == 120 && Action.AMALGAM.price() == 200,
                    "agreed initial values");
            System.out.println("HiveSpendJournalTest: PASS (fake NBT, supplied evidence, local filesystem)");
        } finally {
            try (var paths = Files.walk(dir)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (IOException e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
