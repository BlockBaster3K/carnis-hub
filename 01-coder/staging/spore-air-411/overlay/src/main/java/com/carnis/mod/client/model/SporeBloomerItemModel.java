package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.item.SporeBloomerItem;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

/** Модель 3D-предмета Споровика: те же geo/текстура/анимация, что у блока. */
public final class SporeBloomerItemModel extends GeoModel<SporeBloomerItem> {
    @Override public ResourceLocation getModelResource(SporeBloomerItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "geo/block/spore_bloomer.geo.json");
    }

    @Override public ResourceLocation getTextureResource(SporeBloomerItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "textures/block/spore_bloomer.png");
    }

    @Override public ResourceLocation getAnimationResource(SporeBloomerItem item) {
        return new ResourceLocation(CarnisMod.MOD_ID, "animations/block/spore_bloomer.animation.json");
    }
    @Override public net.minecraft.client.renderer.RenderType getRenderType(SporeBloomerItem item, ResourceLocation texture) {
        return net.minecraft.client.renderer.RenderType.entityTranslucent(texture);
    }
}
