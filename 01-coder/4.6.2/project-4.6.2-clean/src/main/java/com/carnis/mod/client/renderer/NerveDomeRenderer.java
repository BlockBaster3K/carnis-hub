package com.carnis.mod.client.renderer;

import com.carnis.mod.block.entity.NerveDomeCoreBlockEntity;
import com.carnis.mod.client.model.NerveDomeGeoModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import software.bernie.geckolib.renderer.GeoBlockRenderer;

public final class NerveDomeRenderer extends GeoBlockRenderer<NerveDomeCoreBlockEntity> {
    public NerveDomeRenderer(BlockEntityRendererProvider.Context context) {
        super(new NerveDomeGeoModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
