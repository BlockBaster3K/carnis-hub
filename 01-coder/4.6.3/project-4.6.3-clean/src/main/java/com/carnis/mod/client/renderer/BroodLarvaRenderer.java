package com.carnis.mod.client.renderer;

import com.carnis.mod.client.model.BroodLarvaModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import com.carnis.mod.entity.BroodLarvaEntity;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import software.bernie.geckolib.renderer.GeoEntityRenderer;

public final class BroodLarvaRenderer extends GeoEntityRenderer<BroodLarvaEntity> {
    public BroodLarvaRenderer(EntityRendererProvider.Context context) {
        super(context, new BroodLarvaModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
        this.shadowRadius = 0.28F;
    }
}
