package com.carnis.mod.client.renderer;

import com.carnis.mod.block.entity.ThornWhipBlockEntity;
import com.carnis.mod.client.model.BarbedWhipGeoModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import software.bernie.geckolib.renderer.GeoBlockRenderer;

public final class ThornWhipRenderer extends GeoBlockRenderer<ThornWhipBlockEntity> {
    public ThornWhipRenderer(BlockEntityRendererProvider.Context context) {
        super(new BarbedWhipGeoModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
