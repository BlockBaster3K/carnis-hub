package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.ThornWhipBlockEntity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

public final class BarbedWhipGeoModel extends GeoModel<ThornWhipBlockEntity> {
    @Override public ResourceLocation getModelResource(ThornWhipBlockEntity whip) {
        return new ResourceLocation(CarnisMod.MOD_ID, "geo/block/thorn_whip.geo.json");
    }
    @Override public ResourceLocation getTextureResource(ThornWhipBlockEntity whip) {
        return new ResourceLocation(CarnisMod.MOD_ID, "textures/block/thorn_whip.png");
    }
    @Override public ResourceLocation getAnimationResource(ThornWhipBlockEntity whip) {
        return new ResourceLocation(CarnisMod.MOD_ID, "animations/block/thorn_whip.animation.json");
    }
}
