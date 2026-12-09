import com.carnis.mod.economy.HiveEconomyData;
import com.carnis.mod.economy.HiveStarterJournal;
import com.carnis.mod.economy.HiveStarterJournal.Result;
import com.carnis.mod.economy.HiveStarterJournal.Stage;
import com.carnis.mod.economy.HiveOwnership;
import com.carnis.mod.economy.HiveSpendJournal;
import com.carnis.mod.economy.HiveSpendJournal.Action;
import com.carnis.mod.economy.HiveSpendJournal.Evidence;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;
public final class HiveStarterJournalTest {
    static void check(boolean v, String s) { if (!v) throw new AssertionError(s); }
    static UUID id() { return UUID.randomUUID(); }
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("carnis-starter-");
        try {
            Path file = dir.resolve("economy.dat"); HiveEconomyData initial = HiveEconomyData.emptyImage();
            HiveStarterJournal.Plan a = new HiveStarterJournal.Plan(id(),id(),1,id());
            try { initial.startFocusDurably(a); throw new AssertionError("unbound accepted"); }
            catch (IllegalStateException expected) { }
            check(initial.starter(a.source()) == null, "unbound did not grant");
            HiveEconomyData data = HiveEconomyData.bootstrapNew(file, initial);
            check(data.startFocusDurably(a) == Result.APPLIED, "new starter");
            check(data.available(a.hive()) == 150 && data.reserve(a.hive()) == 0, "usable starter grant");
            check(data.block(1).instance().equals(a.anchor()) && data.block(1).kind() == HiveOwnership.BlockKind.FOCUS, "focus binding");
            check(data.startFocusDurably(a) == Result.ALREADY_APPLIED && data.available(a.hive()) == 150, "retry no credit");
            check(data.startFocus(new HiveStarterJournal.Plan(a.source(),id(),2,id())) == Result.CONFLICT, "same source no new hive");
            check(data.startFocus(new HiveStarterJournal.Plan(id(),id(),1,id())) == Result.CONFLICT, "same location no new grant");
            check(data.startFocus(new HiveStarterJournal.Plan(a.anchor(),id(),3,id())) == Result.CONFLICT, "cross-role reused identity");
            UUID child = id();
            var spawn = HiveSpendJournal.Plan.initialPrice(id(), a.hive(), Action.LARVA);
            check(data.beginSpend(spawn) == HiveSpendJournal.Result.APPLIED, "150 can fund 80 larva");
            check(data.settleSpend(spawn.transaction(), Evidence.SUCCEEDED) == HiveSpendJournal.Result.APPLIED, "larva paid");
            check(data.available(a.hive()) == 70, "starter remainder");
            check(data.matureFocus(a.hive(),2,child) == Result.NO_HEART && data.reserve(a.hive()) == 0, "no phantom maturity");
            check(data.bindBlock(2,child,a.hive(),HiveOwnership.BlockKind.HEART), "registered heart");
            check(data.matureFocus(a.hive(),2,id()) == Result.NO_HEART, "wrong instance");
            check(data.matureFocus(a.hive(),2,child) == Result.APPLIED && data.reserve(a.hive()) == 100, "reserve activated");
            check(data.matureFocus(a.hive(),2,child) == Result.ALREADY_APPLIED, "maturity idempotent");
            UUID secondHeart=id();
            check(data.bindBlock(4,secondHeart,a.hive(),HiveOwnership.BlockKind.HEART), "second infected heart bound");
            check(data.matureFocus(a.hive(),4,secondHeart)==Result.APPLIED && data.starter(a.source()).hearts().size()==2, "additional infected heart origin recorded");
            check(data.matureFocus(a.hive(),4,id())==Result.NO_HEART, "unrelated identity cannot claim origin");
            var growth = HiveSpendJournal.Plan.initialPrice(id(),a.hive(),Action.INFECT_BLOCK);
            check(data.beginSpend(growth) == HiveSpendJournal.Result.NO_FUNDS, "protects reserve");
            var emergency = HiveSpendJournal.Plan.initialPrice(id(),a.hive(),Action.REINFORCEMENT_LIGHT);
            check(data.beginSpend(emergency) == HiveSpendJournal.Result.APPLIED, "defense can spend reserve");
            check(data.settleSpend(emergency.transaction(), Evidence.FAILED_WITHOUT_EFFECT) == HiveSpendJournal.Result.APPLIED, "refund");
            check(data.starter(a.source()).hearts().contains(new HiveStarterJournal.HeartOrigin(2L, child)), "natural heart provenance");
            check(data.removeBlock(1,a.anchor()) && data.removeBlock(2,child), "destroyed centers");
            data.save(file.toFile()); HiveEconomyData reloaded = HiveEconomyData.openExisting(file);
            check(reloaded.starter(a.source()).stage() == Stage.MATURE && reloaded.starter(a.source()).hearts().contains(new HiveStarterJournal.HeartOrigin(2L, child)) && reloaded.starter(a.source()).hearts().contains(new HiveStarterJournal.HeartOrigin(4L, secondHeart)) && reloaded.available(a.hive()) == 70, "funds survive centers");
            check(reloaded.startFocus(new HiveStarterJournal.Plan(id(),id(),1,id())) == Result.CONFLICT, "position tombstone survives");
            HiveStarterJournal.Plan b = new HiveStarterJournal.Plan(id(),id(),3,id());
            check(reloaded.startFocus(b) == Result.APPLIED && reloaded.available(b.hive()) == 150 && reloaded.available(a.hive()) == 70, "independent hive");
            // Detect corruption rather than silently selecting another reserve.
            var broken = reloaded.save(new net.minecraft.nbt.CompoundTag());
            broken.getList("Starters", 10).getCompound(0).putString("Stage", "INVALID");
            var disk = new net.minecraft.nbt.CompoundTag(); disk.put("data", broken); Path corrupt = dir.resolve("corrupt.dat");
            net.minecraft.nbt.NbtIo.writeCompressed(disk, corrupt.toFile());
            try { HiveEconomyData.openExisting(corrupt); throw new AssertionError("bad stage accepted"); }
            catch (IOException expected) { }
            System.out.println("HiveStarterJournalTest: PASS (simulated origins; fake NBT)");
        } finally {
            try (var paths = Files.walk(dir)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (IOException e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
