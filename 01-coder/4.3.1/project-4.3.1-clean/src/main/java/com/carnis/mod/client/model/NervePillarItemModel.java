package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.item.NervePillarItem;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

/** Модель 3D-предмета Нервного Столба: те же geo/текстура/анимация, что у блока. */
public final class NervePillarItemModel extends GeoModel<NervePillarItem> {
    @Override public ResourceLocation getModelResource(NervePillarItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "geo/block/nerve_pillar.geo.json");
    }

    @Override public ResourceLocation getTextureResource(NervePillarItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "textures/block/nerve_pillar.png");
    }

    @Override public ResourceLocation getAnimationResource(NervePillarItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "animations/block/nerve_pillar.animation.json");
    }
}
