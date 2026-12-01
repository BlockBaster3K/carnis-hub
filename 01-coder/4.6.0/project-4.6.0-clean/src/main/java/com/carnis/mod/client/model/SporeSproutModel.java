package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.SporeSproutBlockEntity;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.DefaultedBlockGeoModel;

public final class SporeSproutModel extends DefaultedBlockGeoModel<SporeSproutBlockEntity> {
    public SporeSproutModel() { super(new ResourceLocation(CarnisMod.MOD_ID, "spore_sprout")); }
    @Override public RenderType getRenderType(SporeSproutBlockEntity entity, ResourceLocation texture) {
        return RenderType.entityTranslucent(texture);
    }
}
