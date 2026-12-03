package com.carnis.mod.client.renderer;

import com.carnis.mod.block.entity.SporeBloomerBlockEntity;
import com.carnis.mod.client.model.SporeBloomerModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import software.bernie.geckolib.renderer.GeoBlockRenderer;

public final class SporeBloomerRenderer extends GeoBlockRenderer<SporeBloomerBlockEntity> {
    public SporeBloomerRenderer(BlockEntityRendererProvider.Context context) {
        super(new SporeBloomerModel());
        // Слой свечения (Р-3): циан-маска художника (spore_bloomer_glowmask.png, #00FFFF).
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
