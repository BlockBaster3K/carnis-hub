package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.item.BoneScytheItem;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

public final class BoneScytheItemModel extends GeoModel<BoneScytheItem> {
    @Override public ResourceLocation getModelResource(BoneScytheItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "geo/item/bone_scythe.geo.json");
    }
    @Override public ResourceLocation getTextureResource(BoneScytheItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "textures/item/bone_scythe_geo.png");
    }
    @Override public ResourceLocation getAnimationResource(BoneScytheItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "animations/item/bone_scythe.animation.json");
    }
}
