package com.carnis.mod.ecology;

import com.carnis.mod.init.ModItemTags;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

import java.util.Set;

/** Invoked only from a flesh block's random tick; no world or block scan. */
public final class MaggotForaging {
    /** Готовое мясо личинки тоже едят (сырое есть в теге carnis:raw_meats). */
    private static final Set<Item> COOKED_MEAT = Set.of(Items.COOKED_BEEF,
            Items.COOKED_PORKCHOP, Items.COOKED_CHICKEN, Items.COOKED_MUTTON, Items.COOKED_RABBIT);
    private MaggotForaging() { }

    public static boolean isEdibleMeat(ItemStack stack) {
        return stack.is(ModItemTags.RAW_MEATS) || COOKED_MEAT.contains(stack.getItem());
    }

    /** No item provenance or owner receipt: do not consume or credit the legacy fund. */
    public static void onFleshRandomTick(ServerLevel level, BlockPos pos) {
        // Disabled until a provenance-safe item settlement is implemented.
    }
}
