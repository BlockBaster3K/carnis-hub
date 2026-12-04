package net.minecraft.world.entity.item;
import net.minecraft.world.item.ItemStack;
public class ItemEntity extends net.minecraft.world.entity.Entity {
 private ItemStack stack; public Runnable testHook;public boolean testThrowsAfter;
 public ItemEntity(ItemStack stack){this.stack=stack;}
 public ItemStack getItem(){return stack;}
 public void setItem(ItemStack stack){this.stack=stack;if(testHook!=null)testHook.run();if(testThrowsAfter)throw new IllegalStateException("after set");}
 @Override public void discard(){super.discard();if(testHook!=null)testHook.run();if(testThrowsAfter)throw new IllegalStateException("after discard");}
}
