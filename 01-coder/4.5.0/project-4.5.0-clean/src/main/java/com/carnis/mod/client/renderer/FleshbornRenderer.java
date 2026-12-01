package com.carnis.mod.client.renderer;

import com.carnis.mod.client.model.FleshbornModel;
import com.carnis.mod.entity.FleshbornEntity;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.api.distmarker.OnlyIn;
import software.bernie.geckolib.renderer.GeoEntityRenderer;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;

@OnlyIn(Dist.CLIENT)
public final class FleshbornRenderer
        extends GeoEntityRenderer<FleshbornEntity> {
    public FleshbornRenderer(EntityRendererProvider.Context context) {
        super(context, new FleshbornModel());
        this.shadowRadius = 0.45F;
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
