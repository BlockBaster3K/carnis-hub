package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.item.OssifiedScytheItem;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

public final class OssifiedScytheItemModel extends GeoModel<OssifiedScytheItem> {
    @Override public ResourceLocation getModelResource(OssifiedScytheItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "geo/item/ossified_scythe.geo.json");
    }
    @Override public ResourceLocation getTextureResource(OssifiedScytheItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "textures/item/ossified_scythe_geo.png");
    }
    @Override public ResourceLocation getAnimationResource(OssifiedScytheItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "animations/item/ossified_scythe.animation.json");
    }
}
