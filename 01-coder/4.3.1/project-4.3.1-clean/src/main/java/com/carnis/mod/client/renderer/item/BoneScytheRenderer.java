package com.carnis.mod.client.renderer.item;

import com.carnis.mod.client.model.BoneScytheItemModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import com.carnis.mod.item.BoneScytheItem;
import software.bernie.geckolib.renderer.GeoItemRenderer;

public final class BoneScytheRenderer extends GeoItemRenderer<BoneScytheItem> {
    public BoneScytheRenderer() {
        super(new BoneScytheItemModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
