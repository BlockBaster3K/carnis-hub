package com.carnis.mod.init;

import com.carnis.mod.CarnisMod;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;

public final class ModItemTags {
    /** Любое сырое мясо и сырая рыба — личинки биомассы едят всё это (и помимо останков). */
    public static final TagKey<Item> RAW_MEATS = TagKey.create(
            Registries.ITEM,
            new ResourceLocation(CarnisMod.MOD_ID, "raw_meats")
    );

    private ModItemTags() {
    }
}
