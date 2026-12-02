package com.carnis.mod.client.renderer;

import com.carnis.mod.block.entity.AllSeeingEyeBlockEntity;
import com.carnis.mod.client.model.AllSeeingEyeGeoModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import software.bernie.geckolib.renderer.GeoBlockRenderer;

public final class AllSeeingEyeRenderer extends GeoBlockRenderer<AllSeeingEyeBlockEntity> {
    public AllSeeingEyeRenderer(BlockEntityRendererProvider.Context context) {
        super(new AllSeeingEyeGeoModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
