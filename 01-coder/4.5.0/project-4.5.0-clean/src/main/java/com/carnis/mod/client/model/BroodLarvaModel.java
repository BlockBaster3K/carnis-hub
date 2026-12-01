package com.carnis.mod.client.model;

import com.carnis.mod.entity.BroodLarvaEntity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

public final class BroodLarvaModel extends GeoModel<BroodLarvaEntity> {
    @Override public ResourceLocation getModelResource(BroodLarvaEntity entity) {
        return new ResourceLocation("carnis", "geo/entity/brood_larva.geo.json");
    }
    @Override public ResourceLocation getTextureResource(BroodLarvaEntity entity) {
        return new ResourceLocation("carnis", "textures/entity/brood_larva.png");
    }
    @Override public ResourceLocation getAnimationResource(BroodLarvaEntity entity) {
        return new ResourceLocation("carnis", "animations/entity/brood_larva.animation.json");
    }
}
