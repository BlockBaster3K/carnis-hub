package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.item.SinewShieldItem;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

public final class SinewShieldItemModel extends GeoModel<SinewShieldItem> {
    @Override public ResourceLocation getModelResource(SinewShieldItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "geo/item/sinew_shield.geo.json");
    }
    @Override public ResourceLocation getTextureResource(SinewShieldItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "textures/item/sinew_shield_geo.png");
    }
    @Override public ResourceLocation getAnimationResource(SinewShieldItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "animations/item/sinew_shield.animation.json");
    }
}
