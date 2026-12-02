package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.SentinelBeaconBlockEntity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;

/** Дозорная Игла: регистрация блока — {@code sentinel_spire}, арт шага 2 мастер-оверхолла. */
public final class WatchNeedleGeoModel extends GeoModel<SentinelBeaconBlockEntity> {
    @Override public ResourceLocation getModelResource(SentinelBeaconBlockEntity beacon) {
        return new ResourceLocation(CarnisMod.MOD_ID, "geo/block/watch_needle.geo.json");
    }
    @Override public ResourceLocation getTextureResource(SentinelBeaconBlockEntity beacon) {
        return new ResourceLocation(CarnisMod.MOD_ID, "textures/block/watch_needle.png");
    }
    @Override public ResourceLocation getAnimationResource(SentinelBeaconBlockEntity beacon) {
        return new ResourceLocation(CarnisMod.MOD_ID, "animations/block/watch_needle.animation.json");
    }
}
