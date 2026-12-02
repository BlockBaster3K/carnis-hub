package com.carnis.mod.fluid;

import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.client.extensions.common.IClientFluidTypeExtensions;
import net.minecraftforge.fluids.FluidType;
import java.util.function.Consumer;

public final class GastricAcidType extends FluidType {
    public GastricAcidType() {
        super(FluidType.Properties.create().density(1900).viscosity(2600));
    }

    @Override
    public void initializeClient(Consumer<IClientFluidTypeExtensions> consumer) {
        consumer.accept(new IClientFluidTypeExtensions() {
            @Override public ResourceLocation getStillTexture() { return new ResourceLocation("carnis", "block/gastric_acid_still"); }
            @Override public ResourceLocation getFlowingTexture() { return new ResourceLocation("carnis", "block/gastric_acid_flow"); }
            @Override public int getTintColor() { return 0xFF3DE052; }
        });
    }
}
