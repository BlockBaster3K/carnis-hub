import com.carnis.mod.block.entity.FleshVeinsBlockEntity;
import net.minecraft.core.BlockPos; import net.minecraft.world.level.block.state.BlockState; import net.minecraft.nbt.CompoundTag; import java.util.UUID;
public class VeinBlockEntityTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static CompoundTag save(FleshVeinsBlockEntity b)throws Exception{var m=FleshVeinsBlockEntity.class.getDeclaredMethod("saveAdditional",CompoundTag.class);m.setAccessible(true);var tag=new CompoundTag();m.invoke(b,tag);return tag;}
 public static void main(String[] args)throws Exception{
  var b=new FleshVeinsBlockEntity(new BlockPos(),new BlockState());var hive=UUID.randomUUID();var tx=UUID.randomUUID();var parentId=UUID.randomUUID();var parentPos=new BlockPos(7,8,9);
  UUID lineage=b.identity(); b.setParent(parentPos,parentId);b.setAbsorptionPending(true);
  check(b.bindEconomicIdentity(hive,tx) && !b.bindEconomicIdentity(UUID.randomUUID(),tx),"bind once");
  check(b.observeJam(true,123,100)==0 && b.observeJam(true,123,400)==300,"jam accumulates only observed time");
  var c=new FleshVeinsBlockEntity(new BlockPos(),new BlockState()); c.load(save(b));
  check(c.observeJam(true,123,10000)==300 && c.observeJam(true,123,10300)==600,"unloaded time not counted across NBT reload");
  c.clearJam();check(c.observeJam(true,123,10500)==0,"neighbour update resets maturation");
  check(hive.equals(c.economicHiveId())&&tx.equals(c.economicInstanceId())&&lineage.equals(c.identity()),"economic and lineage IDs saved");
  check(parentId.equals(c.parentIdentity())&&parentPos.equals(c.parentPos())&&c.absorptionPending(),"existing parent and pending absorption preserved");
  var corrupt=new CompoundTag();corrupt.putUUID("carnis:economy_hive",hive);c.load(corrupt);
  check(!c.economicIdentityValid() && !c.bindEconomicIdentity(hive,tx),"bad NBT not rebound");
  var out=save(c);check(out.hasUUID("carnis:economy_hive")&&!out.hasUUID("carnis:economy_instance"),"bad NBT preserved");
  System.out.println("VeinBlockEntityTest: PASS (actual entity with stubbed NBT)");
 }
}
