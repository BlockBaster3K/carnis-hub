package com.carnis.mod.client.renderer;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.FleshBulbBlock;
import com.carnis.mod.block.entity.FleshBulbBlockEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;

/**
 * Циан-шов Луковицы (§3.16 мастер-оверхолла): статичная модель художника
 * остаётся MODEL-шейпом, поверх неё этот BER дорисовывает атлас варианта
 * ({@code flesh_bulb_e.png}, прозрачный фон и циановый крест) на полной
 * яркости; видимость зависит от окружающего освещения. Геометрия печётся в рантайме из тех же
 * JSON-моделей, что и сам блок (см. {@link FleshBulbEmissiveBaker}), поэтому
 * шов физически не может «отстать» от модели: совпадают элементы, фейсы и
 * мировой трансформ блока и случайный XZ-сдвиг; смещение наружу +0.0025.
 */
public final class FleshBulbEmissiveRenderer implements BlockEntityRenderer<FleshBulbBlockEntity> {
    private static final RenderType TYPE_HANG = RenderType.entityTranslucent(
            FleshBulbEmissiveBaker.emissiveTexture(true));
    private static final RenderType TYPE_FLOOR = RenderType.entityTranslucent(
            FleshBulbEmissiveBaker.emissiveTexture(false));

    public FleshBulbEmissiveRenderer(BlockEntityRendererProvider.Context context) { }

    @Override
    public void render(FleshBulbBlockEntity be, float partialTick, PoseStack pose,
                       MultiBufferSource buffers, int packedLight, int packedOverlay) {
        float glowAlpha = GlowLight.alpha(be, partialTick);
        if (glowAlpha <= 0.001F) return;
        boolean hanging = be.getBlockState().getValue(FleshBulbBlock.HANGING);
        boolean pulsing = be.getBlockState().getValue(FleshBulbBlock.PULSING);
        float[][] quads = FleshBulbEmissiveBaker.quads(hanging, pulsing);
        if (quads.length == 0) return;
        VertexConsumer out = buffers.getBuffer(hanging ? TYPE_HANG : TYPE_FLOOR);
        // The block copies CRIMSON_ROOTS' XZ offset. ModelBlockRenderer
        // translates by BlockState.getOffset; the block-entity pass must match.
        var level = be.getLevel();
        if (level == null) return;
        var offset = be.getBlockState().getOffset(level, be.getBlockPos());
        pose.pushPose();
        try {
            pose.translate(offset.x, offset.y, offset.z);
            var matrix = pose.last().pose();
            var normal = pose.last().normal();
            for (float[] quad : quads) {
                float nx = quad[20], ny = quad[21], nz = quad[22];
                for (int i = 0; i < 4; i++) {
                    int b = i * 5;
                    out.vertex(matrix, quad[b], quad[b + 1], quad[b + 2])
                            .color(1.0F, 1.0F, 1.0F, glowAlpha)
                            .uv(quad[b + 3], quad[b + 4])
                            .overlayCoords(OverlayTexture.NO_OVERLAY)
                            .uv2(LightTexture.FULL_BRIGHT)
                            .normal(normal, nx, ny, nz)
                            .endVertex();
                }
            }
        } finally {
            pose.popPose();
        }
    }
}
