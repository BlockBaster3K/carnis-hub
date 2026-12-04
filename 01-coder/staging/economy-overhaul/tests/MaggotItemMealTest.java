import com.carnis.mod.entity.BiomassMaggotEntity;
import com.carnis.mod.world.MaggotItemMeal;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.event.ForgeEventFactory;
import java.nio.file.Files;

public final class MaggotItemMealTest {
 static void check(boolean b,String message){if(!b)throw new AssertionError(message);}
 static <T extends Entity> T add(ServerLevel l,T e){e.testLevel=l;l.testEntities.put(e.getUUID(),e);return e;}
 static ItemEntity meat(ServerLevel l,int count){return add(l,new ItemEntity(new ItemStack(new Item(),true,count)));}
 static int fed(BiomassMaggotEntity e){return e.getPersistentData().getInt(BiomassMaggotEntity.FED_COUNT);}
 static boolean attempt(ServerLevel l,BiomassMaggotEntity e,ItemEntity i){var s=MaggotItemMeal.capture(l,e,i);return s!=null && ForgeEventFactory.getMobGriefingEvent(l,e) && MaggotItemMeal.consume(s);}
 public static void main(String[]args)throws Exception {
  var root=Files.createTempDirectory("maggot-meal-");
  try{
   var l=new ServerLevel(new MinecraftServer(root),"overworld");var e=add(l,new BiomassMaggotEntity());
   var item=meat(l,3);var s=MaggotItemMeal.capture(l,e,item);check(s!=null && MaggotItemMeal.consume(s),"normal stack accepted");
   check(item.getItem().getCount()==2 && fed(e)==1 && !MaggotItemMeal.consume(s),"one item and one feed, snapshot cannot replay");
   var one=meat(l,1);check(attempt(l,e,one) && one.isRemoved() && fed(e)==2,"last item discarded and progress applied");
   var uneatable=add(l,new ItemEntity(new ItemStack(new Item(),false,3)));check(MaggotItemMeal.capture(l,e,uneatable)==null,"non-meat rejected");
   var no=meat(l,2);l.testGriefing=false;check(!attempt(l,e,no) && no.getItem().getCount()==2 && fed(e)==2,"mob griefing refusal");l.testGriefing=true;
   var swapped=meat(l,2);var original=swapped.getItem();ForgeEventFactory.testMobGriefingHook=()->swapped.setItem(original.copy());
   check(!attempt(l,e,swapped) && swapped.getItem().getCount()==2 && fed(e)==2,"hook replaced item stack with identical copy");ForgeEventFactory.testMobGriefingHook=null;
   var modified=meat(l,2);s=MaggotItemMeal.capture(l,e,modified);modified.getItem().testTag="changed";
   check(!MaggotItemMeal.consume(s) && modified.getItem().getCount()==2 && fed(e)==2,"in-place tag mutation detected");
   var count=meat(l,3);s=MaggotItemMeal.capture(l,e,count);count.getItem().shrink(1);
   check(!MaggotItemMeal.consume(s) && count.getItem().getCount()==2 && fed(e)==2,"in-place count mutation detected");
   var moved=meat(l,2);s=MaggotItemMeal.capture(l,e,moved);moved.testPos=new BlockPos(10,64,0);
   check(!MaggotItemMeal.consume(s) && moved.getItem().getCount()==2,"moved target not consumed");
   var missing=meat(l,2);missing.testPos=new BlockPos(1,64,0);s=MaggotItemMeal.capture(l,e,missing);l.testUnloaded.add(missing.blockPosition());
   check(!MaggotItemMeal.consume(s) && fed(e)==2,"unloaded actor/target denied");l.testUnloaded.clear();
   var impostor=meat(l,2);s=MaggotItemMeal.capture(l,e,impostor);var replica=new ItemEntity(impostor.getItem().copy());replica.uuid=impostor.uuid;add(l,replica);
   check(!MaggotItemMeal.consume(s) && fed(e)==2,"same UUID item replacement denied");
   var uncertain=meat(l,2);uncertain.testHook=()->uncertain.getItem().shrink(1);
   check(!attempt(l,e,uncertain) && uncertain.getItem().isEmpty() && fed(e)==2,"in-place post-set mutation cannot alter expected count");
   var cloned=meat(l,2);cloned.testHook=()->{cloned.testHook=null;cloned.setItem(cloned.getItem().copy());};
   check(!attempt(l,e,cloned) && cloned.getItem().getCount()==1 && fed(e)==2,"identical post-set stack replacement cannot prove meal");
   var altered=meat(l,2);altered.testHook=()->e.getPersistentData().putInt(BiomassMaggotEntity.FED_COUNT,77);
   check(!attempt(l,e,altered) && fed(e)==77,"callback progress change not overwritten");e.getPersistentData().putInt(BiomassMaggotEntity.FED_COUNT,2);
   var thrown=meat(l,2);thrown.testThrowsAfter=true;s=MaggotItemMeal.capture(l,e,thrown);
   check(!MaggotItemMeal.consume(s) && thrown.getItem().getCount()==1 && fed(e)==2 && !MaggotItemMeal.consume(s),"exception after mutation no progress or stale replay");
   var nested=meat(l,2);var ticket=MaggotItemMeal.capture(l,e,nested);nested.testHook=()->{
    check(MaggotItemMeal.capture(l,e,nested)==null && !MaggotItemMeal.consume(ticket),"reentrant same item fenced");
   };check(MaggotItemMeal.consume(ticket) && fed(e)==3,"normal outer action survives reentrant callback");
   var far=meat(l,1);far.testHook=()->e.testPos=new BlockPos(10,64,0);
   check(!attempt(l,e,far) && far.isRemoved() && fed(e)==3,"actor moved on discard: no progress");e.testPos=new BlockPos(0,64,0);
   var replacedActor=meat(l,2);s=MaggotItemMeal.capture(l,e,replacedActor);var clone=new BiomassMaggotEntity();clone.uuid=e.uuid;add(l,clone);
   check(!MaggotItemMeal.consume(s) && replacedActor.getItem().getCount()==2,"same UUID actor replacement denied");add(l,e);
   e.getPersistentData().putInt(BiomassMaggotEntity.FED_COUNT,Integer.MAX_VALUE);var max=meat(l,2);
   check(attempt(l,e,max) && fed(e)==Integer.MAX_VALUE,"fed count saturates instead of overflowing");
   e.getPersistentData().putInt(BiomassMaggotEntity.FED_COUNT,-1);check(MaggotItemMeal.capture(l,e,meat(l,2))==null,"negative feeding state fails closed");
   System.out.println("MaggotItemMealTest: PASS (actual meal, stubbed entities and simulated callbacks)");
  }finally{ForgeEventFactory.testMobGriefingHook=null;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception ex){throw new RuntimeException(ex);}});}}
 }
}
