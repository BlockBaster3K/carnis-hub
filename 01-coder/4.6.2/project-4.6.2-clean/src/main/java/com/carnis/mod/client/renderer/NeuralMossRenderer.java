package com.carnis.mod.client.renderer;

import com.carnis.mod.block.entity.NeuralMossBlockEntity;
import com.carnis.mod.client.model.NeuralMossModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import software.bernie.geckolib.renderer.GeoBlockRenderer;

public final class NeuralMossRenderer extends GeoBlockRenderer<NeuralMossBlockEntity> {
    public NeuralMossRenderer(BlockEntityRendererProvider.Context context) {
        super(new NeuralMossModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
