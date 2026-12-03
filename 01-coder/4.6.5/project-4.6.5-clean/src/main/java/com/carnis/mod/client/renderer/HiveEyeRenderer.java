package com.carnis.mod.client.renderer;

import com.carnis.mod.block.entity.HiveEyeBlockEntity;
import com.carnis.mod.client.model.HiveEyeModel;
import com.carnis.mod.client.renderer.layer.OptionalGlowLayer;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.renderer.RenderType;
import software.bernie.geckolib.cache.object.GeoBone;
import software.bernie.geckolib.core.animatable.model.CoreGeoBone;
import software.bernie.geckolib.renderer.GeoBlockRenderer;

public final class HiveEyeRenderer extends GeoBlockRenderer<HiveEyeBlockEntity> {
    public HiveEyeRenderer(BlockEntityRendererProvider.Context context) {
        super(new HiveEyeModel());
        addRenderLayer(new OptionalGlowLayer<>(this));
    }

    /**
     * Око рисуется на полную яркость (фикс 3.18.1): мир вокруг тёмный,
     * а {@code packedLight} от блок-сущности делал глаз почти чёрным.
     * Свет блока ({@code lightLevel}) не трогаем — только рендер тела.
     *
     * <p>Override именно {@code renderRecursively}, а не {@code render(...)}:
     * в иерархии geckolib {@code GeoBlockRenderer} кладёт в метод
     * {@code render(BlockEntity, ...)}, а подставленный интерфейс
     * {@code BlockEntityRenderer<HiveEyeBlockEntity>} — {@code render(HiveEyeBlockEntity, ...)};
     * эразуры совпадают, и объявить любой из них в подклассе = name clash
     * (CI-прогоны 46259038347 / 46259531203). В {@code renderRecursively}
     * оба метода подставляются одинаково ({@code T = HiveEyeBlockEntity}),
     * поэтому суперкласс корректно делегирует сюда.
     */
    @Override
    public void renderRecursively(PoseStack poseStack, HiveEyeBlockEntity animatable, GeoBone bone,
                                  RenderType renderType, MultiBufferSource bufferSource, VertexConsumer buffer,
                                  boolean isReRender, float partialTick, int packedLight, int packedOverlay,
                                  float red, float green, float blue, float alpha) {
        super.renderRecursively(poseStack, animatable, bone, renderType, bufferSource, buffer, isReRender,
                partialTick, LightTexture.FULL_BRIGHT, packedOverlay, red, green, blue, alpha);
    }

    public static void applyEyePose(HiveEyeBlockEntity eye, CoreGeoBone eyeball, CoreGeoBone pupilFissure, float partialTick) {
        if (eye == null || eyeball == null || pupilFissure == null) return;
        float yaw = eye.trackingYaw(partialTick);
        float pitch = eye.trackingPitch(partialTick);
        eyeball.setRotY(-yaw);
        eyeball.setRotX(-pitch);
        eyeball.setScaleX(eye.irisPulseScale(partialTick));
        eyeball.setScaleY(eye.irisPulseScale(partialTick));
        pupilFissure.setRotY(0.0F);
        pupilFissure.setRotX(0.0F);
        float distanceScale = eye.hasTrackingTarget() ? eye.pupilDistanceScale(partialTick) : 1.0F;
        pupilFissure.setScaleX(distanceScale);
        pupilFissure.setScaleY(distanceScale * eye.pupilScaleY(partialTick));
    }
}
