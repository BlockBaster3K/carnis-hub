package com.carnis.mod.client.model;

import com.carnis.mod.entity.FleshbornEntity;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.api.distmarker.OnlyIn;
import software.bernie.geckolib.model.GeoModel;

@OnlyIn(Dist.CLIENT)
public final class FleshbornModel extends GeoModel<FleshbornEntity> {
    @Override public ResourceLocation getModelResource(FleshbornEntity entity) {
        return new ResourceLocation("carnis", "geo/entity/carnis_fleshborn.geo.json");
    }
    @Override public ResourceLocation getTextureResource(FleshbornEntity entity) {
        return new ResourceLocation("carnis", "textures/entity/carnis_fleshborn.png");
    }
    @Override public ResourceLocation getAnimationResource(FleshbornEntity entity) {
        return new ResourceLocation("carnis", "animations/entity/carnis_fleshborn.animation.json");
    }
}
