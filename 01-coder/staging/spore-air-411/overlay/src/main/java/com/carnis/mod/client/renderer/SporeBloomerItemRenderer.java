package com.carnis.mod.client.renderer;

import com.carnis.mod.client.model.SporeBloomerItemModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import com.carnis.mod.item.SporeBloomerItem;
import software.bernie.geckolib.renderer.GeoItemRenderer;

public final class SporeBloomerItemRenderer extends GeoItemRenderer<SporeBloomerItem> {
    public SporeBloomerItemRenderer() {
        super(new SporeBloomerItemModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
