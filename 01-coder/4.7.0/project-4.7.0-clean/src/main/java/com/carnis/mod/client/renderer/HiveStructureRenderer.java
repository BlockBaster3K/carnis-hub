package com.carnis.mod.client.renderer;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;

/**
 * Эмиссивный циан-проход структур Улья (2026-12-01).
 *
 * <p>Рисует квады {@link HiveGlowBakery} поверх статичной модели блока в
 * полный яркость ({@code LightTexture.FULL_BRIGHT}) — циан-маски
 * {@code *_glowmask.png} светятся в темноте. Базовая модель НЕ отключается
 * ({@code getRenderShape} у блоков — обычный MODEL), поэтому при любом
 * сбое свечение просто не появится.
 *
 * <p>Это НЕ Geckolib-проход: блоки структур — ванильные JSON-модели,
 * применение {@code GeoBlockRenderer+OptionalGlowLayer} невозможно без
 * geo-моделей. Используется прецедент §3.16 jar ({@code FleshBulbEmissiveRenderer}).
 *
 * <p>Отказобезопасность: весь проход обёрнут в {@code try/catch}; полная
 * трассировка логируется ONCE, далее — молчим (спама в лог не будет),
 * блок продолжает рендериться без свечения.
 */
public final class HiveStructureRenderer implements BlockEntityRenderer<HiveStructureBlockEntity> {
    private static boolean failureLogged;

    public HiveStructureRenderer(BlockEntityRendererProvider.Context context) {
    }

    @Override
    public void render(HiveStructureBlockEntity be, float partialTick, PoseStack pose,
                       MultiBufferSource buffers, int packedLight, int packedOverlay) {
        try {
            if (be.getLevel() == null) {
                return;
            }
            float alpha = GlowLight.alpha(be, partialTick);
            if (alpha <= 0.001F) return;
            var state = be.getBlockState();
            boolean structure = state.is(com.carnis.mod.init.ModBlocks.SYNAPTIC_PYLON.get())
                    || state.is(com.carnis.mod.init.ModBlocks.RIB_BARRICADE.get())
                    || state.is(com.carnis.mod.init.ModBlocks.SPORE_TENDRILS.get())
                    || state.is(com.carnis.mod.init.ModBlocks.SPORE_TENDRILS_PLANT.get());
            draw(structure ? HiveGlowBakery.glow(state) : HiveGlowBakery.bakedGlow(be.getLevel(), be.getBlockPos(), state), pose, buffers, alpha);
        } catch (Throwable t) {
            if (!failureLogged) {
                failureLogged = true;
                CarnisMod.LOGGER.error("HiveGlow: эмиссивный проход структур Улья упал и отключён "
                        + "до следующей перезагрузки ресурсов; блоки остаются видимыми без свечения", t);
            }
        }
    }

    /** Same fullbright pass for models whose baked UVs/weighted variants matter. */
    public static void renderBakedGlow(net.minecraft.world.level.Level level,
                                       net.minecraft.core.BlockPos pos,
                                       net.minecraft.world.level.block.state.BlockState state,
                                       PoseStack pose, MultiBufferSource buffers, float partialTick) {
        try {
            var be = level.getBlockEntity(pos);
            if (be == null) return;
            float alpha = GlowLight.alpha(be, partialTick);
            if (alpha <= 0.001F) return;
            draw(HiveGlowBakery.bakedGlow(level, pos, state), pose, buffers, alpha);
        } catch (Throwable t) {
            if (!failureLogged) {
                failureLogged = true;
                CarnisMod.LOGGER.error("HiveGlow: baked emissive pass failed; base model remains visible", t);
            }
        }
    }

    private static void draw(java.util.List<HiveGlowBakery.QuadSet> sets,
                             PoseStack pose, MultiBufferSource buffers, float alpha) {
        var matrix = pose.last().pose();
        var normal = pose.last().normal();
        for (HiveGlowBakery.QuadSet set : sets) {
            if (set.quads.length == 0) continue;
            VertexConsumer out = buffers.getBuffer(RenderType.entityTranslucent(set.texture));
            for (float[] quad : set.quads) {
                float nx = quad[20], ny = quad[21], nz = quad[22];
                for (int i = 0; i < 4; i++) {
                    int b = i * 5;
                    out.vertex(matrix, quad[b], quad[b + 1], quad[b + 2])
                            .color(1.0F, 1.0F, 1.0F, alpha)
                            .uv(quad[b + 3], quad[b + 4])
                            .overlayCoords(OverlayTexture.NO_OVERLAY)
                            .uv2(LightTexture.FULL_BRIGHT)
                            .normal(normal, nx, ny, nz)
                            .endVertex();
                }
            }
        }
    }
}
