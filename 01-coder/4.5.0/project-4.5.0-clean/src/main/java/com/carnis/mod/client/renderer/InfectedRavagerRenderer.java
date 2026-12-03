package com.carnis.mod.client.renderer;

import com.carnis.mod.client.model.SecondWaveInfectedModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import com.carnis.mod.entity.InfectedRavagerEntity;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import software.bernie.geckolib.renderer.GeoEntityRenderer;

public final class InfectedRavagerRenderer extends GeoEntityRenderer<InfectedRavagerEntity> {
    public InfectedRavagerRenderer(EntityRendererProvider.Context context) {
        super(context, new SecondWaveInfectedModel<>());
        addRenderLayer(new OptionalGlowLayer<>(this));
        this.shadowRadius = 1.0F;
    }

    /** N2: красная вспышка урона — см. {@link HurtFlash}. */
    @Override
    public software.bernie.geckolib.core.object.Color getRenderColor(
            InfectedRavagerEntity animatable, float partialTick, int packedLight) {
        return HurtFlash.of(animatable.hurtTime, animatable.deathTime);
    }
}
