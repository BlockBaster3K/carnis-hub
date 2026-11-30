package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.AllSeeingEyeBlockEntity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

public final class AllSeeingEyeGeoModel extends GeoModel<AllSeeingEyeBlockEntity> {
    @Override public ResourceLocation getModelResource(AllSeeingEyeBlockEntity eye) {
        return new ResourceLocation(CarnisMod.MOD_ID, "geo/block/all_seeing_eye.geo.json");
    }
    @Override public ResourceLocation getTextureResource(AllSeeingEyeBlockEntity eye) {
        return new ResourceLocation(CarnisMod.MOD_ID, "textures/block/all_seeing_eye.png");
    }
    @Override public ResourceLocation getAnimationResource(AllSeeingEyeBlockEntity eye) {
        return new ResourceLocation(CarnisMod.MOD_ID, "animations/block/all_seeing_eye.animation.json");
    }
}
