package com.carnis.mod.client.renderer.item;

import com.carnis.mod.client.model.OssifiedScytheItemModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import com.carnis.mod.item.OssifiedScytheItem;
import software.bernie.geckolib.renderer.GeoItemRenderer;

public final class OssifiedScytheRenderer extends GeoItemRenderer<OssifiedScytheItem> {
    public OssifiedScytheRenderer() {
        super(new OssifiedScytheItemModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
