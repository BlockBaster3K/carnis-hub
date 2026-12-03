package com.carnis.mod.client.renderer;

import com.carnis.mod.block.entity.FleshVeinsBlockEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;

/** The regular multipart cutout model remains visible; this adds only the glow pass. */
public final class FleshVeinsRenderer implements BlockEntityRenderer<FleshVeinsBlockEntity> {
    public FleshVeinsRenderer(BlockEntityRendererProvider.Context context) { }

    @Override
    public void render(FleshVeinsBlockEntity be, float partialTick, PoseStack pose,
                       MultiBufferSource buffers, int packedLight, int packedOverlay) {
        if (be.getLevel() != null) {
            HiveStructureRenderer.renderBakedGlow(be.getLevel(), be.getBlockPos(),
                    be.getBlockState(), pose, buffers, partialTick);
        }
    }
}
