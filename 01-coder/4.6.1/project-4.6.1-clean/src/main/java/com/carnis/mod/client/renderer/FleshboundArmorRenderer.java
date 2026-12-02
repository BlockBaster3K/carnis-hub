package com.carnis.mod.client.renderer;

import com.carnis.mod.client.model.FleshboundArmorModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import com.carnis.mod.item.armor.FleshboundArmorItem;
import software.bernie.geckolib.cache.object.GeoBone;
import software.bernie.geckolib.renderer.GeoArmorRenderer;

import javax.annotation.Nullable;

public final class FleshboundArmorRenderer extends GeoArmorRenderer<FleshboundArmorItem> {
    public FleshboundArmorRenderer() {
        super(new FleshboundArmorModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
    }

    @Nullable @Override public GeoBone getHeadBone() { return getGeoModel().getBone("bipedHead").orElse(null); }
    @Nullable @Override public GeoBone getBodyBone() { return getGeoModel().getBone("bipedBody").orElse(null); }
    @Nullable @Override public GeoBone getRightArmBone() { return getGeoModel().getBone("bipedRightArm").orElse(null); }
    @Nullable @Override public GeoBone getLeftArmBone() { return getGeoModel().getBone("bipedLeftArm").orElse(null); }
    @Nullable @Override public GeoBone getRightLegBone() { return getGeoModel().getBone("bipedRightLeg").orElse(null); }
    @Nullable @Override public GeoBone getLeftLegBone() { return getGeoModel().getBone("bipedLeftLeg").orElse(null); }
    @Nullable @Override public GeoBone getRightBootBone() { return getGeoModel().getBone("bipedRightBoot").orElse(null); }
    @Nullable @Override public GeoBone getLeftBootBone() { return getGeoModel().getBone("bipedLeftBoot").orElse(null); }
}
