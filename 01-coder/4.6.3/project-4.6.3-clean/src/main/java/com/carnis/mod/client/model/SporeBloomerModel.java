package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.SporeBloomerBlockEntity;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.api.distmarker.OnlyIn;
import software.bernie.geckolib.model.DefaultedBlockGeoModel;

@OnlyIn(Dist.CLIENT)
public final class SporeBloomerModel
        extends DefaultedBlockGeoModel<SporeBloomerBlockEntity> {
    public SporeBloomerModel() {
        super(new ResourceLocation(CarnisMod.MOD_ID, "spore_bloomer"));
    }

    @Override
    public RenderType getRenderType(SporeBloomerBlockEntity animatable, ResourceLocation texture) {
        return RenderType.entityTranslucent(texture);
    }
}
