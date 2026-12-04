import com.carnis.mod.economy.HiveNodeIdentity;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.Tag;
import java.util.UUID;
public final class HiveNodeIdentityTest {
    static void check(boolean b, String msg) { if (!b) throw new AssertionError(msg); }
    public static void main(String[] args) {
        UUID hive = UUID.randomUUID(), other = UUID.randomUUID(), instance = UUID.randomUUID();
        HiveNodeIdentity heart = HiveNodeIdentity.readBlock(new CompoundTag());
        check(heart.isValid() && !heart.isBound() && heart.hive() == null, "old unbound heart");
        check(heart.bind(hive, instance) && heart.bind(hive, instance), "bind and repeat");
        check(!heart.bind(other, instance) && !heart.bind(hive, UUID.randomUUID()), "never reassign");
        CompoundTag saved = new CompoundTag(); heart.write(saved);
        HiveNodeIdentity loaded = HiveNodeIdentity.readBlock(saved);
        check(loaded.isValid() && loaded.isBound() && hive.equals(loaded.hive()) && instance.equals(loaded.instance()), "heart roundtrip");
        CompoundTag half = new CompoundTag(); half.putUUID("carnis:economy_hive", hive);
        HiveNodeIdentity invalid = HiveNodeIdentity.readBlock(half);
        check(!invalid.isValid() && !invalid.bind(other, instance), "partial record quarantined");
        CompoundTag preserved = new CompoundTag(); invalid.write(preserved);
        check(preserved.hasUUID("carnis:economy_hive") && !HiveNodeIdentity.readBlock(preserved).isValid(), "partial preserved");
        CompoundTag bad = new CompoundTag(); bad.put("carnis:economy_hive", new Tag()); bad.putUUID("carnis:economy_instance", instance);
        invalid = HiveNodeIdentity.readBlock(bad); preserved = new CompoundTag(); invalid.write(preserved);
        check(!HiveNodeIdentity.readBlock(preserved).isValid(), "bad raw tag survives");
        UUID entity = UUID.randomUUID();
        HiveNodeIdentity nexus = HiveNodeIdentity.readEntity(new CompoundTag(), entity);
        check(!nexus.bind(hive, UUID.randomUUID()) && nexus.bind(hive, entity), "entity UUID cannot change");
        CompoundTag nexusSaved = new CompoundTag(); nexus.write(nexusSaved);
        check(HiveNodeIdentity.readEntity(nexusSaved, entity).hive().equals(hive), "entity roundtrip");
        bad = new CompoundTag(); bad.put("carnis:economy_hive", new Tag());
        HiveNodeIdentity badEntity = HiveNodeIdentity.readEntity(bad, entity);
        CompoundTag badEntitySaved = new CompoundTag(); badEntity.write(badEntitySaved);
        check(!badEntity.isValid() && !HiveNodeIdentity.readEntity(badEntitySaved, entity).isValid(), "invalid entity preserved");
        System.out.println("HiveNodeIdentityTest: PASS (stubbed NBT)");
    }
}
