import com.carnis.mod.economy.HiveTreasuryData;
import com.carnis.mod.economy.TreasuryLedger.Priority;
import com.carnis.mod.economy.TreasuryLedger.ImportResult;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import java.util.UUID;

public final class HiveTreasuryDataTest {
    static void check(boolean b, String message) { if (!b) throw new AssertionError(message); }
    static void quarantined(CompoundTag tag) {
        HiveTreasuryData bad = HiveTreasuryData.load(tag);
        check(!bad.isHealthy() && !bad.isDirty(), "quarantined clean");
        try { bad.create(UUID.randomUUID(), 0, 0); throw new AssertionError("write allowed"); }
        catch (IllegalStateException expected) { }
        try { bad.save(new CompoundTag()); throw new AssertionError("save allowed"); }
        catch (IllegalStateException expected) { }
    }
    public static void main(String[] args) {
        UUID hive = UUID.randomUUID(), tx = UUID.randomUUID();
        HiveTreasuryData data = new HiveTreasuryData();
        check(data.create(hive, 130, 100) && data.isDirty(), "dirty create");
        check(data.tryReserve(hive, tx, 30, Priority.GROWTH), "hold");
        check(data.importOnce("legacy-heart", hive, 20) == ImportResult.APPLIED, "import once");
        CompoundTag saved = data.save(new CompoundTag());
        HiveTreasuryData loaded = HiveTreasuryData.load(saved);
        check(loaded.available(hive) == 120 && loaded.held(hive) == 30, "hold persisted");
        check(loaded.importOnce("legacy-heart", hive, 20) == ImportResult.ALREADY_APPLIED, "receipt persisted");
        check(loaded.refund(tx) && loaded.available(hive) == 150 && loaded.isDirty(), "refund persisted hold");
        check(HiveTreasuryData.load(loaded.save(new CompoundTag())).held(hive) == 0, "no stale hold");
        quarantined(new CompoundTag());
        CompoundTag wrongVersion = new CompoundTag(); wrongVersion.putInt("Version", 2);
        wrongVersion.put("Accounts", new ListTag()); wrongVersion.put("Holds", new ListTag());
        quarantined(wrongVersion);
        CompoundTag invalid = new CompoundTag(); invalid.putInt("Version", 1);
        ListTag badAccounts = new ListTag(); badAccounts.add(new CompoundTag());
        invalid.put("Accounts", badAccounts); invalid.put("Holds", new ListTag());
        quarantined(invalid);
        System.out.println("HiveTreasuryDataTest: PASS (stubbed Minecraft API)");
    }
}
