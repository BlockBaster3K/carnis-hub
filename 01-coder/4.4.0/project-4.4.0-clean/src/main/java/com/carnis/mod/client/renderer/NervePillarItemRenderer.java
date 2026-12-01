package com.carnis.mod.client.renderer;

import com.carnis.mod.client.model.NervePillarItemModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import com.carnis.mod.item.NervePillarItem;
import software.bernie.geckolib.renderer.GeoItemRenderer;

public final class NervePillarItemRenderer extends GeoItemRenderer<NervePillarItem> {
    public NervePillarItemRenderer() {
        super(new NervePillarItemModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
