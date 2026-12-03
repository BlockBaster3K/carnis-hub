package com.carnis.mod.client.renderer;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.BoneNeedleProjectile;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import com.mojang.math.Axis;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;

/**
 * Боневая игла Needle Arbalest / Siege Mode: тонкий стержень из кости
 * с тёмным наконечником; рендерится процедурно, без geo-модели.
 */
public final class BoneNeedleRenderer extends EntityRenderer<BoneNeedleProjectile> {
    private static final ResourceLocation TEXTURE =
            new ResourceLocation(CarnisMod.MOD_ID, "textures/entity/bone_needle.png");
    private static final int BONE = 0;
    private static final int TIP = 1;

    public BoneNeedleRenderer(EntityRendererProvider.Context context) {
        super(context);
        shadowRadius = 0.0F;
    }

    @Override
    public void render(BoneNeedleProjectile needle, float entityYaw, float partialTick,
                       PoseStack poseStack, MultiBufferSource buffers, int packedLight) {
        poseStack.pushPose();
        poseStack.mulPose(Axis.YP.rotationDegrees(Mth.rotLerp(partialTick, needle.yRotO, needle.getYRot()) - 90.0F));
        poseStack.mulPose(Axis.ZP.rotationDegrees(Mth.lerp(partialTick, needle.xRotO, needle.getXRot())));
        VertexConsumer vertices = buffers.getBuffer(RenderType.entityCutoutNoCull(TEXTURE));
        // Стержень и наконечник — по мотивам DartRenderer, всего два сэмпла.
        box(poseStack, vertices, packedLight, -0.45F, -0.012F, -0.012F, 0.38F, 0.012F, 0.012F, BONE);
        box(poseStack, vertices, packedLight, 0.38F, -0.016F, -0.016F, 0.58F, 0.016F, 0.016F, TIP);
        box(poseStack, vertices, packedLight, -0.48F, -0.035F, -0.006F, -0.38F, 0.035F, 0.006F, BONE);
        box(poseStack, vertices, packedLight, -0.48F, -0.006F, -0.035F, -0.38F, 0.006F, 0.035F, BONE);
        poseStack.popPose();
        super.render(needle, entityYaw, partialTick, poseStack, buffers, packedLight);
    }

    private static void box(PoseStack stack, VertexConsumer out, int light,
                            float x0, float y0, float z0, float x1, float y1, float z1, int swatch) {
        float u = (swatch * 4.0F + 2.0F) / 32.0F;
        float v = 0.5F;
        face(stack, out, light, u, v, -1, 0, 0, x0,y0,z0, x0,y0,z1, x0,y1,z1, x0,y1,z0);
        face(stack, out, light, u, v,  1, 0, 0, x1,y0,z1, x1,y0,z0, x1,y1,z0, x1,y1,z1);
        face(stack, out, light, u, v, 0, -1, 0, x0,y0,z1, x0,y0,z0, x1,y0,z0, x1,y0,z1);
        face(stack, out, light, u, v, 0,  1, 0, x0,y1,z0, x0,y1,z1, x1,y1,z1, x1,y1,z0);
        face(stack, out, light, u, v, 0, 0, -1, x1,y0,z0, x0,y0,z0, x0,y1,z0, x1,y1,z0);
        face(stack, out, light, u, v, 0, 0,  1, x0,y0,z1, x1,y0,z1, x1,y1,z1, x0,y1,z1);
    }

    private static void face(PoseStack stack, VertexConsumer out, int light, float u, float v,
                             float nx, float ny, float nz,
                             float ax, float ay, float az, float bx, float by, float bz,
                             float cx, float cy, float cz, float dx, float dy, float dz) {
        PoseStack.Pose pose = stack.last();
        vertex(pose, out, light, u, v, nx, ny, nz, ax, ay, az);
        vertex(pose, out, light, u, v, nx, ny, nz, bx, by, bz);
        vertex(pose, out, light, u, v, nx, ny, nz, cx, cy, cz);
        vertex(pose, out, light, u, v, nx, ny, nz, dx, dy, dz);
    }

    private static void vertex(PoseStack.Pose pose, VertexConsumer out, int light, float u, float v,
                               float nx, float ny, float nz, float x, float y, float z) {
        out.vertex(pose.pose(), x, y, z).color(255, 255, 255, 255).uv(u, v)
                .overlayCoords(OverlayTexture.NO_OVERLAY).uv2(light)
                .normal(pose.normal(), nx, ny, nz).endVertex();
    }

    @Override
    public ResourceLocation getTextureLocation(BoneNeedleProjectile needle) {
        return TEXTURE;
    }
}
