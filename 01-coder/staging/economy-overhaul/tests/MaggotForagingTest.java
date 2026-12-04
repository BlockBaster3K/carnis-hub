import com.carnis.mod.ecology.MaggotForaging;
import net.minecraft.world.item.*;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.core.BlockPos;
public final class MaggotForagingTest {
 static void check(boolean v,String message){if(!v)throw new AssertionError(message);}
 public static void main(String[] args){
  check(MaggotForaging.isEdibleMeat(new ItemStack(Items.COOKED_BEEF,false)),"cooked meat remains recognized");
  check(MaggotForaging.isEdibleMeat(new ItemStack(new Item(),true)),"raw meat tag recognized");
  check(!MaggotForaging.isEdibleMeat(new ItemStack(new Item(),false)),"other item denied");
  MaggotForaging.onFleshRandomTick(new ServerLevel(),new BlockPos());
  System.out.println("MaggotForagingTest: PASS (actual helper, minimal item/world stubs)");
 }
}
