package com.carnis.mod.client.model;

import com.carnis.mod.entity.CarnisSkystalkerEntity;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.api.distmarker.OnlyIn;
import software.bernie.geckolib.model.GeoModel;

@OnlyIn(Dist.CLIENT)
public final class CarnisSkystalkerModel extends GeoModel<CarnisSkystalkerEntity> {
    @Override public ResourceLocation getModelResource(CarnisSkystalkerEntity entity) {
        return new ResourceLocation("carnis", "geo/entity/carnis_skystalker.geo.json");
    }
    @Override public ResourceLocation getTextureResource(CarnisSkystalkerEntity entity) {
        return new ResourceLocation("carnis", "textures/entity/carnis_skystalker.png");
    }
    @Override public ResourceLocation getAnimationResource(CarnisSkystalkerEntity entity) {
        return new ResourceLocation("carnis", "animations/entity/carnis_skystalker.animation.json");
    }
}
