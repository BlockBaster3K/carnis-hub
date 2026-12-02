package com.carnis.mod.client.renderer.item;

import com.carnis.mod.client.model.SinewShieldItemModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import com.carnis.mod.item.SinewShieldItem;
import software.bernie.geckolib.renderer.GeoItemRenderer;

public final class SinewShieldRenderer extends GeoItemRenderer<SinewShieldItem> {
    public SinewShieldRenderer() {
        super(new SinewShieldItemModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
    }
}
