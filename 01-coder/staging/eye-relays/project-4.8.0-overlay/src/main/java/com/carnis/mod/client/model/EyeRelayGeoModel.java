package com.carnis.mod.client.model;
import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.EyeRelayBlockEntity;
import net.minecraft.resources.ResourceLocation;
import software.bernie.geckolib.model.GeoModel;
public final class EyeRelayGeoModel extends GeoModel<EyeRelayBlockEntity> {
    @Override public net.minecraft.client.renderer.RenderType getRenderType(EyeRelayBlockEntity relay, ResourceLocation texture) {
        return net.minecraft.client.renderer.RenderType.entityCutoutNoCull(texture);
    }
    @Override public ResourceLocation getModelResource(EyeRelayBlockEntity relay) { return new ResourceLocation(CarnisMod.MOD_ID, "geo/block/synaptic_relay_pylon.geo.json"); }
    @Override public ResourceLocation getTextureResource(EyeRelayBlockEntity relay) { return new ResourceLocation(CarnisMod.MOD_ID, "textures/block/synaptic_relay_pylon.png"); }
    @Override public ResourceLocation getAnimationResource(EyeRelayBlockEntity relay) { return new ResourceLocation(CarnisMod.MOD_ID, "animations/block/synaptic_relay_pylon.animation.json"); }
}
