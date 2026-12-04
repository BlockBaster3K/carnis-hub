import com.carnis.mod.block.entity.HiveStructureBlockEntity; import com.carnis.mod.init.ModBlocks; import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.state.BlockState; import net.minecraft.nbt.CompoundTag; import java.util.UUID;
public class BufferBlockEntityTest {
 static void check(boolean v,String m){if(!v)throw new AssertionError(m);}
 static CompoundTag save(HiveStructureBlockEntity b)throws Exception{var m=HiveStructureBlockEntity.class.getDeclaredMethod("saveAdditional",CompoundTag.class);m.setAccessible(true);var t=new CompoundTag();m.invoke(b,t);return t;}
 public static void main(String[] args)throws Exception{
  var h=UUID.randomUUID();var tx=UUID.randomUUID();
  for(var block:new ModBlocks.Holder[]{ModBlocks.VEINED_SOIL,ModBlocks.CALCIFIED_STONE,ModBlocks.POROUS_BONE_BLOCK,ModBlocks.NECROTIC_LOG,ModBlocks.SPORE_MEMBRANE_LEAVES}){
   var state=new BlockState();state.type=block.get();var be=new HiveStructureBlockEntity(new BlockPos(),state);
   check(be.bindEconomicBuffer(h,tx) && !be.bindEconomicBuffer(UUID.randomUUID(),tx),"allowed buffer and immutable identity");
   var restored=new HiveStructureBlockEntity(new BlockPos(),state);restored.load(save(be));
   check(h.equals(restored.economicHiveId())&&tx.equals(restored.economicInstanceId()),"actual NBT roundtrip");
   var corrupt=new CompoundTag();corrupt.putUUID("carnis:economy_hive",h);restored.load(corrupt);
   check(!restored.economicIdentityValid()&&!restored.bindEconomicBuffer(h,tx)&&save(restored).hasUUID("carnis:economy_hive"),"invalid identity preserved");
  }
  for(var block:new ModBlocks.Holder[]{ModBlocks.SYNAPTIC_PYLON,ModBlocks.RIB_BARRICADE,ModBlocks.OTHER}){
   var state=new BlockState();state.type=block.get();check(!new HiveStructureBlockEntity(new BlockPos(),state).bindEconomicBuffer(h,tx),"other shared BE refuses buffer identity");
  }
  System.out.println("BufferBlockEntityTest: PASS (actual entity, fake NBT and block types)");
 }
}
