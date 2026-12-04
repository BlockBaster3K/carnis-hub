package net.minecraft.world.item;
public final class ItemStack {
 private final Item item; private final boolean raw;
 public ItemStack(Item item,boolean raw) { this.item=item;this.raw=raw; }
 public boolean is(Object tag) { return raw && tag == com.carnis.mod.init.ModItemTags.RAW_MEATS; }
 public Item getItem() { return item; }
}
