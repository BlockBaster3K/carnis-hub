package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.HiveEyeBlockEntity;
import com.carnis.mod.client.renderer.HiveEyeRenderer;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.core.animatable.model.CoreGeoBone;
import software.bernie.geckolib.core.animation.AnimationState;
import software.bernie.geckolib.model.GeoModel;

public final class HiveEyeModel extends GeoModel<HiveEyeBlockEntity> {
    @Override
    public void setCustomAnimations(HiveEyeBlockEntity eye, long instanceId, AnimationState<HiveEyeBlockEntity> state) {
        super.setCustomAnimations(eye, instanceId, state);
        CoreGeoBone eyeball = getAnimationProcessor().getBone("eyeball");
        CoreGeoBone pupilFissure = getAnimationProcessor().getBone("pupil_fissure");
        if (eyeball != null && pupilFissure != null) {
            HiveEyeRenderer.applyEyePose(eye, eyeball, pupilFissure, (float) state.getPartialTick());
        }
    }

    @Override
    public ResourceLocation getModelResource(HiveEyeBlockEntity object) {
        return new ResourceLocation(CarnisMod.MOD_ID, "geo/entity/hive_eye.geo.json");
    }

    @Override
    public ResourceLocation getTextureResource(HiveEyeBlockEntity object) {
        return new ResourceLocation(CarnisMod.MOD_ID, "textures/entity/hive_eye.png");
    }

    @Override
    public ResourceLocation getAnimationResource(HiveEyeBlockEntity object) {
        return new ResourceLocation(CarnisMod.MOD_ID, "animations/entity/hive_eye.animation.json");
    }
}
