import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.nbt.CompoundTag;
import java.util.UUID;
public class SeedFleshBlockEntityTest {
    static void check(boolean b,String m) { if(!b) throw new AssertionError(m); }
    static CompoundTag save(FleshTransitionBlockEntity flesh) throws Exception {
        var m=FleshTransitionBlockEntity.class.getDeclaredMethod("saveAdditional",CompoundTag.class); m.setAccessible(true);
        var tag=new CompoundTag(); m.invoke(flesh,tag); return tag;
    }
    public static void main(String[] args) throws Exception {
        var flesh=new FleshTransitionBlockEntity(new BlockPos(),new BlockState());
        var hive=UUID.randomUUID(); var tx=UUID.randomUUID();
        check(flesh.economicIdentityValid() && flesh.economicHiveId()==null,"initial unbound");
        check(flesh.bindEconomicIdentity(hive,tx) && !flesh.bindEconomicIdentity(UUID.randomUUID(),tx),"immutable binding");
        var other=new FleshTransitionBlockEntity(new BlockPos(),new BlockState()); other.load(save(flesh));
        check(hive.equals(other.economicHiveId()) && tx.equals(other.economicInstanceId()),"real entity NBT roundtrip");
        var broken=new CompoundTag(); broken.putUUID("carnis:economy_hive",hive); other.load(broken);
        check(!other.economicIdentityValid() && !other.bindEconomicIdentity(hive,tx),"corrupt identity cannot bind");
        var preserved=save(other); check(preserved.hasUUID("carnis:economy_hive") && !preserved.hasUUID("carnis:economy_instance"),"corruption preserved");
        System.out.println("SeedFleshBlockEntityTest: PASS (actual entity with stubbed NBT)");
    }
}
