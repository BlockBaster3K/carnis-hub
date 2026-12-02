package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.NerveDomeCoreBlockEntity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

public final class NerveDomeGeoModel extends GeoModel<NerveDomeCoreBlockEntity> {
    @Override public ResourceLocation getModelResource(NerveDomeCoreBlockEntity core) {
        return new ResourceLocation(CarnisMod.MOD_ID, "geo/block/nerve_dome.geo.json");
    }
    @Override public ResourceLocation getTextureResource(NerveDomeCoreBlockEntity core) {
        return new ResourceLocation(CarnisMod.MOD_ID, "textures/block/nerve_dome.png");
    }
    @Override public ResourceLocation getAnimationResource(NerveDomeCoreBlockEntity core) {
        return new ResourceLocation(CarnisMod.MOD_ID, "animations/block/nerve_dome.animation.json");
    }
}
