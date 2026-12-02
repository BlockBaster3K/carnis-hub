package com.carnis.mod.client.renderer;

import com.carnis.mod.client.model.SecondWaveInfectedModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import com.carnis.mod.entity.InfectedEndermanEntity;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import software.bernie.geckolib.renderer.GeoEntityRenderer;

public final class InfectedEndermanRenderer extends GeoEntityRenderer<InfectedEndermanEntity> {
    public InfectedEndermanRenderer(EntityRendererProvider.Context context) {
        super(context, new SecondWaveInfectedModel<>());
        addRenderLayer(new OptionalGlowLayer<>(this));
        this.shadowRadius = 0.5F;
    }

    /** N2: красная вспышка урона — см. {@link HurtFlash}. */
    @Override
    public software.bernie.geckolib.core.object.Color getRenderColor(
            InfectedEndermanEntity animatable, float partialTick, int packedLight) {
        return HurtFlash.of(animatable.hurtTime, animatable.deathTime);
    }
}
