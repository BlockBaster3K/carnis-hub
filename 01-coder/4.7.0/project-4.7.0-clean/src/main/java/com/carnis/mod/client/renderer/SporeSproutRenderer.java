package com.carnis.mod.client.renderer;

import com.carnis.mod.block.entity.SporeSproutBlockEntity;
import com.carnis.mod.client.model.SporeSproutModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import software.bernie.geckolib.renderer.GeoBlockRenderer;

public final class SporeSproutRenderer extends GeoBlockRenderer<SporeSproutBlockEntity> {
    public SporeSproutRenderer(BlockEntityRendererProvider.Context context) {
        super(new SporeSproutModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
