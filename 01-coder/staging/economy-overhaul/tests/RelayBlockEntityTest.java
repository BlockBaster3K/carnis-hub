import com.carnis.mod.block.entity.EyeRelayBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.level.block.state.BlockState;
import java.util.UUID;
public final class RelayBlockEntityTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 public static void main(String[] args){
  var p=new BlockPos(0,64,0);var eye=new BlockPos(1,64,1);var token=UUID.randomUUID();var instance=UUID.randomUUID();
  var block=new EyeRelayBlockEntity(p,new BlockState());block.bind(eye,1,token,instance);
  CompoundTag saved=block.saveForTest();var loaded=new EyeRelayBlockEntity(p,new BlockState());loaded.load(saved);
  check(eye.equals(loaded.eyePos())&&loaded.slot()==1&&token.equals(loaded.token())&&instance.equals(loaded.economicEyeInstance()),"all fields survive NBT");
  saved.remove("EconomyEyeInstance");loaded.load(saved);
  check(loaded.eyePos().equals(eye)&&loaded.economicEyeInstance()==null,"missing anchor fails closed");
  saved.putString("EconomyEyeInstance","invalid");loaded.load(saved);check(loaded.economicEyeInstance()==null,"bad type fails closed");
  saved.putUUID("EconomyEyeInstance",instance);saved.putString("Slot","invalid");loaded.load(saved);
  check(loaded.eyePos()==null&&loaded.token()==null&&loaded.economicEyeInstance()==null,"bad slot type fails closed");
  saved.putInt("Slot",2);loaded.load(saved);check(loaded.eyePos()==null,"out-of-range slot fails closed");
  loaded.load(new CompoundTag());check(loaded.eyePos()==null&&loaded.token()==null&&loaded.economicEyeInstance()==null,"reloading empty tag clears stale state");
  var legacy=new EyeRelayBlockEntity(p,new BlockState());legacy.bind(eye,0,token,null);
  check(!legacy.saveForTest().hasUUID("EconomyEyeInstance"),"unproven eye is never given an ID");
  System.out.println("RelayBlockEntityTest: PASS (actual relay BE, fake NBT and game stubs)");
 }
}
