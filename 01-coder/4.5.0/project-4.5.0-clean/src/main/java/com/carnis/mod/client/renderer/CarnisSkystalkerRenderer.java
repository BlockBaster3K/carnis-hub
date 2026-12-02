package com.carnis.mod.client.renderer;

import com.carnis.mod.client.model.CarnisSkystalkerModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import com.carnis.mod.entity.CarnisSkystalkerEntity;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.api.distmarker.OnlyIn;
import software.bernie.geckolib.renderer.GeoEntityRenderer;

@OnlyIn(Dist.CLIENT)
public final class CarnisSkystalkerRenderer extends GeoEntityRenderer<CarnisSkystalkerEntity> {
    public CarnisSkystalkerRenderer(EntityRendererProvider.Context context) {
        super(context, new CarnisSkystalkerModel());
        this.shadowRadius = 0.8F;
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
