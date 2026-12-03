package com.carnis.mod.client.renderer.layer;

import com.carnis.mod.CarnisMod;
import com.mojang.blaze3d.platform.NativeImage;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.Util;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;
import software.bernie.geckolib.cache.object.BakedGeoModel;
import software.bernie.geckolib.core.animatable.GeoAnimatable;
import software.bernie.geckolib.renderer.GeoRenderer;
import software.bernie.geckolib.renderer.layer.AutoGlowingGeoLayer;

import java.util.HashMap;
import java.util.Map;

/** Renders a glow pass only when the optional companion texture is available. */
public final class OptionalGlowLayer<T extends GeoAnimatable> extends AutoGlowingGeoLayer<T> {
    private static final Map<ResourceLocation, Boolean> RESOURCE_CACHE = new HashMap<>();
    private static ResourceManager cachedResourceManager;
    private static final Map<ResourceLocation, Long> WARNING_TIMES = new HashMap<>();
    private static final long WARNING_COOLDOWN_MS = 60_000L;

    public static void clearCaches() { RESOURCE_CACHE.clear(); WARNING_TIMES.clear(); cachedResourceManager = null; }

    private final java.util.function.Predicate<T> enabled;
    public OptionalGlowLayer(GeoRenderer<T> renderer) { this(renderer, value -> true); }
    public OptionalGlowLayer(GeoRenderer<T> renderer, java.util.function.Predicate<T> enabled) {
        super(renderer); this.enabled = enabled;
    }

    /** True, если в glowmask нет ни одного пикселя с ненулевой альфой
     * (или файл не читается как PNG) — Geckolib на таком файле бросает
     * IllegalStateException в AutoGlowingTexture. */
    private static boolean hasNoGlowingPixels(ResourceManager manager, ResourceLocation glowmask) {
        try {
            var optional = manager.getResource(glowmask);
            if (optional.isEmpty()) {
                return true;
            }
            try (var input = optional.get().open();
                 NativeImage image = NativeImage.read(input)) {
                for (int y = 0; y < image.getHeight(); y++) {
                    for (int x = 0; x < image.getWidth(); x++) {
                        // у getPixelRGBA старший байт — альфа (ARGB)
                        if ((image.getPixelRGBA(x, y) & 0xFF000000) != 0) {
                            return false;
                        }
                    }
                }
                return true;
            }
        } catch (Exception e) {
            CarnisMod.LOGGER.warn("Failed to read Optional glowmask {}, skipping glow pass: {}", glowmask, e.getMessage());
            return true;
        }
    }

    @Override
    public void render(PoseStack poseStack, T animatable, BakedGeoModel model, RenderType renderType,
                       MultiBufferSource buffers, VertexConsumer buffer, float partialTick,
                       int packedLight, int packedOverlay) {
        if (!enabled.test(animatable)) return;
        ResourceLocation texture = getTextureResource(animatable);
        String path = texture.getPath();
        if (!path.endsWith(".png")) return;

        ResourceLocation glowmask = new ResourceLocation(texture.getNamespace(),
                path.substring(0, path.length() - 4) + "_glowmask.png");
        ResourceManager manager = Minecraft.getInstance().getResourceManager();
        if (cachedResourceManager != manager) {
            RESOURCE_CACHE.clear();
            WARNING_TIMES.clear();
            cachedResourceManager = manager;
        }
        Boolean present = RESOURCE_CACHE.get(glowmask);
        if (present == null) {
            present = manager.getResource(glowmask).isPresent();
            // Geckolib падает с IllegalStateException "must have at least one pixel",
            // если glowmask целиком прозрачный (у нас так scythe/shield): считаем
            // такой файл отсутствующим и просто пропускаем свечение.
            if (present && hasNoGlowingPixels(manager, glowmask)) {
                CarnisMod.LOGGER.warn("Optional glowmask has no glowing pixels, skipping glow pass: {}", glowmask);
                present = false;
            }
            RESOURCE_CACHE.put(glowmask, present);
        }
        if (!present) {
            long now = Util.getMillis();
            long last = WARNING_TIMES.getOrDefault(glowmask, Long.MIN_VALUE / 2);
            if (now >= last && now - last >= WARNING_COOLDOWN_MS) {
                CarnisMod.LOGGER.warn("Optional glowmask is missing: {}", glowmask);
                WARNING_TIMES.put(glowmask, now);
            }
            return;
        }

        poseStack.pushPose();
        poseStack.scale(1.002F, 1.002F, 1.002F);
        try {
            if (animatable instanceof net.minecraft.world.level.block.entity.BlockEntity be) {
                float alpha = com.carnis.mod.client.renderer.GlowLight.alpha(be, partialTick);
                if (alpha > 0.001F) {
                    RenderType emissive = getRenderType(animatable);
                    getRenderer().reRender(model, poseStack, buffers, animatable, emissive,
                            buffers.getBuffer(emissive), partialTick, net.minecraft.client.renderer.LightTexture.FULL_BRIGHT,
                            net.minecraft.client.renderer.texture.OverlayTexture.NO_OVERLAY, 1, 1, 1, alpha);
                }
            } else {
                super.render(poseStack, animatable, model, renderType, buffers, buffer,
                        partialTick, packedLight, packedOverlay);
            }
        } finally {
            poseStack.popPose();
        }
    }
}
