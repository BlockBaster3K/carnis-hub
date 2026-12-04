import com.carnis.mod.economy.HiveOwnership;
import com.carnis.mod.economy.HiveOwnershipData;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import java.util.UUID;
public final class HiveOwnershipDataTest {
    static void check(boolean v, String msg) { if (!v) throw new AssertionError(msg); }
    static void quarantined(CompoundTag tag) {
        HiveOwnershipData bad = HiveOwnershipData.load(tag);
        check(!bad.isHealthy() && !bad.isDirty(), "quarantined clean");
        try { bad.createHive(UUID.randomUUID()); throw new AssertionError("write allowed"); }
        catch (IllegalStateException expected) { }
        try { bad.save(new CompoundTag()); throw new AssertionError("save allowed"); }
        catch (IllegalStateException expected) { }
    }
    public static void main(String[] args) {
        UUID hive = UUID.randomUUID(), block = UUID.randomUUID(), nexus = UUID.randomUUID();
        HiveOwnershipData d = new HiveOwnershipData();
        check(d.createHive(hive) && d.isDirty(), "created");
        check(d.bindBlock(123, block, hive, HiveOwnership.BlockKind.HEART), "bind block");
        check(d.bindEntity(nexus, hive, HiveOwnership.EntityKind.NEXUS), "bind nexus");
        HiveOwnershipData loaded = HiveOwnershipData.load(d.save(new CompoundTag()));
        check(loaded.block(123).instance().equals(block) && loaded.entity(nexus).hive().equals(hive), "roundtrip");
        check(!loaded.isDirty(), "read is clean");
        check(!loaded.removeBlock(123, UUID.randomUUID()) && !loaded.isDirty(), "stale event no mutation");
        check(loaded.removeBlock(123, block) && loaded.isDirty(), "removal dirty");
        quarantined(new CompoundTag());
        CompoundTag invalid = new CompoundTag(); invalid.putInt("Version", 1);
        ListTag bad = new ListTag(); bad.add(new CompoundTag());
        invalid.put("Hives", bad); invalid.put("Blocks", new ListTag()); invalid.put("Entities", new ListTag());
        quarantined(invalid);
        System.out.println("HiveOwnershipDataTest: PASS (stubbed Minecraft API)");
    }
}
