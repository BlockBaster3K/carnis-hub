package com.carnis.mod.client.renderer;
import com.carnis.mod.block.entity.EyeRelayBlockEntity;
import com.carnis.mod.client.model.EyeRelayGeoModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import software.bernie.geckolib.renderer.GeoBlockRenderer;
public final class EyeRelayRenderer extends GeoBlockRenderer<EyeRelayBlockEntity> {
    public EyeRelayRenderer(BlockEntityRendererProvider.Context context) {
        super(new EyeRelayGeoModel()); addRenderLayer(new OptionalGlowLayer<>(this, EyeRelayBlockEntity::glowEnabled));
    }
}
