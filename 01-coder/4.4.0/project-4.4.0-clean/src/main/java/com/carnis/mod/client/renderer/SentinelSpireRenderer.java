package com.carnis.mod.client.renderer;

import com.carnis.mod.block.entity.SentinelBeaconBlockEntity;
import com.carnis.mod.client.model.WatchNeedleGeoModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import software.bernie.geckolib.renderer.GeoBlockRenderer;

public final class SentinelSpireRenderer extends GeoBlockRenderer<SentinelBeaconBlockEntity> {
    public SentinelSpireRenderer(BlockEntityRendererProvider.Context context) {
        super(new WatchNeedleGeoModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
