import com.carnis.mod.economy.BasinAnchorIdentity;
import net.minecraft.nbt.CompoundTag;
import java.util.UUID;
public final class BasinAnchorIdentityTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    public static void main(String[] args) {
        UUID hive = UUID.randomUUID(), instance = UUID.randomUUID();
        BasinAnchorIdentity a = new BasinAnchorIdentity();
        check(a.isValid() && a.hive() == null && a.center() == null, "unbound");
        check(a.bind(hive, instance, 42) && a.bind(hive, instance, 42), "bind and idempotence");
        check(!a.bind(UUID.randomUUID(), instance, 42) && !a.bind(hive, instance, 43), "cannot change owner or center");
        CompoundTag saved = new CompoundTag(); a.write(saved);
        var b = BasinAnchorIdentity.read(saved);
        check(b.isValid() && hive.equals(b.hive()) && instance.equals(b.instance()) && b.center() == 42L, "identity roundtrip");
        CompoundTag missing = new CompoundTag(); a.write(missing); missing.remove("BasinCenter");
        var broken = BasinAnchorIdentity.read(missing);
        check(!broken.isValid() && !broken.bind(hive, instance, 42), "missing center quarantined");
        CompoundTag written = new CompoundTag(); broken.write(written);
        check(!BasinAnchorIdentity.read(written).isValid(), "missing center stays invalid");
        CompoundTag wrong = new CompoundTag(); a.write(wrong); wrong.putString("BasinCenter", "bad");
        broken = BasinAnchorIdentity.read(wrong); check(!broken.isValid(), "malformed center");
        written = new CompoundTag(); broken.write(written);
        check(!BasinAnchorIdentity.read(written).isValid(), "malformed center remains quarantined");
        CompoundTag orphan = new CompoundTag(); orphan.putLong("BasinCenter", 42);
        check(!BasinAnchorIdentity.read(orphan).isValid(), "center without owner invalid");
        System.out.println("BasinAnchorIdentityTest: PASS (fake NBT)");
    }
}
