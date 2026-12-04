package net.minecraft.world.item;
public final class ItemStack {
 private final Item item;private final boolean raw;private int count;public String testTag="";
 public ItemStack(Item item,boolean raw,int count){this.item=item;this.raw=raw;this.count=count;}
 public boolean is(Object tag){return raw && tag==com.carnis.mod.init.ModItemTags.RAW_MEATS;}
 public Item getItem(){return item;} public int getCount(){return count;} public boolean isEmpty(){return count<=0;}
 public ItemStack copy(){var result=new ItemStack(item,raw,count);result.testTag=testTag;return result;}
 public void shrink(int n){count=Math.max(0,count-n);}
 public static boolean isSameItemSameTags(ItemStack a,ItemStack b){return a.item==b.item && a.raw==b.raw && a.testTag.equals(b.testTag);}
}
