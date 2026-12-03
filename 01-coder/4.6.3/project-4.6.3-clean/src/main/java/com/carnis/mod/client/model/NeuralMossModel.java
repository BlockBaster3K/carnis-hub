package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.NeuralMossBlockEntity;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.DefaultedBlockGeoModel;

public final class NeuralMossModel extends DefaultedBlockGeoModel<NeuralMossBlockEntity> {
    public NeuralMossModel() { super(new ResourceLocation(CarnisMod.MOD_ID, "neural_moss")); }
    @Override public RenderType getRenderType(NeuralMossBlockEntity entity, ResourceLocation texture) {
        return RenderType.entityTranslucent(texture);
    }
}
