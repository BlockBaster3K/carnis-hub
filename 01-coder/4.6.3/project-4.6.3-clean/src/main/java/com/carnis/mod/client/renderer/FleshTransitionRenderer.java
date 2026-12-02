package com.carnis.mod.client.renderer;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.block.FleshTransitions;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import org.joml.Vector3f;

/**
 * Рендер перехода плоти (ТЗ владельца, 2026-11-23: «переход — это не блок»).
 *
 * <p>На каждую грань OWN блока проверяется сосед за ней. Если сосед — плоть
 * <b>старшего</b> тира, к квадрату прибавляется оверлей:
 * <ul>
 *   <li>лицевая грань: полная копия текстуры соседа (файл
 *   {@code block/<tier>_<variant>.png} ровно как есть, 1:1, без перекраса);</li>
 *   <li>четыре прилегающие грани: плавная кромка высеченная от края,
 *   которым грань соприкасается с соседом, — альфа-градиентная копия
 *   текстуры соседа ({@code <tier>_fade_v<n>.png}); высота равна растительности
 *   дёрна на его боковых гранях (~25 % грани, 4 из 16 игровых пикселей).</li>
 * </ul>
 * Несколько старших соседей сразу — оверлеи рисуются на все затронутые
 * самостоятельно, поверх базовой модели. Базовая модель блока сливается
 * первой (непрозрачный проход), оверлеи — полупрозрачным проходом со
 * сдвигом {@code EPS} наружу, поэтому сражаются только с гранью самого блока
 * и не z-fight'ят.
 */
public class FleshTransitionRenderer implements BlockEntityRenderer<FleshTransitionBlockEntity> {
    /** Сдвиг оверлея от грани наружу, чтобы не бороться с базовой моделью за глубину. */
    private static final float EPS = 0.0025F;
    /** Высота кромки: ~4 из 16 игровых пикселей = 25 % грани (как растительность дёрна). */
    private static final float STRIP = 4.0F / 16.0F;
    /** Доля УВ-вертикали fade-текстуры, занятая кромкой (16 строк из 64). */
    private static final float FADE_UV = STRIP;
    /** Корзина кэша рёбер в клиентских тиках (~0.4 с). */
    private static final long CACHE_BUCKET_TICKS = 8L;
    /** Кэш ResourceLocation по строке пути — иначе 2 аллокации на грань на кадр. */
    private static final java.util.Map<String, ResourceLocation> TEX = new java.util.concurrent.ConcurrentHashMap<>();
    private static ResourceLocation tex(String path) {
        return TEX.computeIfAbsent(path, p -> new ResourceLocation(CarnisMod.MOD_ID, p));
    }

    public FleshTransitionRenderer(BlockEntityRendererProvider.Context context) { }

    @Override
    public void render(FleshTransitionBlockEntity be, float partialTick, PoseStack pose,
                       MultiBufferSource buffers, int packedLight, int packedOverlay) {
        Level level = be.getLevel();
        if (level == null) return;
        net.minecraft.core.BlockPos pos = be.getBlockPos();
        BlockState state = level.getBlockState(pos);
        if (state.is(com.carnis.mod.init.ModBlocks.LIVING_FLESH.get())) {
            HiveStructureRenderer.renderBakedGlow(level, pos, state, pose, buffers);
        }
        int own = FleshTransitions.fleshRank(state);
        if (own == 0) return;
        Matrix4f matrix = pose.last().pose();
        Matrix3f normal = pose.last().normal();
        // 3.18.4: рёбра пересчитываются раз на корзину (8 тиков), а не на каждый
        // кадр; на большом поле плоти это снимает расчёт 6 граней × тысячи блоков
        // в каждом из 60 кадров в секунду (просадки FPS с сердцем и органами).
        long bucket = level.getGameTime() / CACHE_BUCKET_TICKS;
        if (be.fleshTransitionCacheBucket() != bucket) {
            int[] tiers = new int[6];
            int[] variants = new int[6];
            for (Direction d : Direction.values()) {
                int tier = FleshTransitions.dominantTier(level, pos, d, own);
                tiers[d.ordinal()] = tier;
                if (tier != 0) variants[d.ordinal()] = FleshTransitions.variantOf(pos.relative(d));
            }
            be.putFleshTransitionCache(bucket, tiers, variants);
        }
        int[] tiers = be.fleshTransitionTiers();
        int[] variants = be.fleshTransitionVariants();
        for (Direction d : Direction.values()) {
            int tier = tiers[d.ordinal()];
            if (tier == 0) continue;
            int variant = variants[d.ordinal()];
            // Лицевая грань — полная копия текстуры соседа, 1:1.
            ResourceLocation faceTex = tex(FleshTransitions.faceTexture(tier, variant));
            VertexConsumer faceBuf = buffers.getBuffer(RenderType.entityTranslucent(faceTex));
            quad(faceBuf, matrix, normal, faceCorners(d), d, packedLight, packedOverlay, 1.0F, null);
            // Четыре прилегающие грани — плавная кромка со стороны лица d.
            ResourceLocation fadeTex = tex(FleshTransitions.fadeTexture(tier, variant));
            VertexConsumer stripBuf = buffers.getBuffer(RenderType.entityTranslucent(fadeTex));
            for (Direction p : FleshTransitions.perpendiculars(d)) {
                stripQuad(stripBuf, matrix, normal, p, d, packedLight, packedOverlay);
            }
        }
    }

    private static boolean isPositive(Direction dir) {
        return dir.getAxisDirection() == Direction.AxisDirection.POSITIVE;
    }

    // --------------------------------------------------------------- квады

    private static Vector3f vec(Direction d) {
        return new Vector3f(d.getNormal().getX(), d.getNormal().getY(), d.getNormal().getZ());
    }

    private static Direction.Axis otherAxis(Direction.Axis a, Direction.Axis b) {
        for (Direction.Axis ax : Direction.Axis.values()) {
            if (ax != a && ax != b) return ax;
        }
        throw new IllegalStateException("нет третьей оси");
    }

    /** Базис грани с нормалью {@code side}: a и b так, что cross(a,b) сонаправлен нормали. */
    private static Vector3f[] basis(Direction side) {
        Vector3f a, b;
        switch (side.getAxis()) {
            case X -> { a = new Vector3f(0, 0, 1); b = new Vector3f(0, 1, 0); }
            case Y -> { a = new Vector3f(1, 0, 0); b = new Vector3f(0, 0, 1); }
            default -> { a = new Vector3f(1, 0, 0); b = new Vector3f(0, 1, 0); }
        }
        if (new Vector3f(a).cross(b).dot(vec(side)) < 0) {
            Vector3f tmp = a; a = b; b = tmp;
        }
        return new Vector3f[]{ a, b };
    }

    /** Четыре угла грани наружу против часовой стрелки; локальные координаты блока [0..1]. */
    private static Vector3f[] faceCorners(Direction side) {
        Vector3f[] ab = basis(side);
        Vector3f a = ab[0], b = ab[1];
        Vector3f n = vec(side);
        Vector3f center = new Vector3f(0.5F, 0.5F, 0.5F).add(new Vector3f(n).mul(0.5F + EPS));
        Vector3f halfA = new Vector3f(a).mul(0.5F);
        Vector3f halfB = new Vector3f(b).mul(0.5F);
        return new Vector3f[]{
                new Vector3f(center).sub(halfA).sub(halfB),
                new Vector3f(center).add(halfA).sub(halfB),
                new Vector3f(center).add(halfA).add(halfB),
                new Vector3f(center).sub(halfA).add(halfB),
        };
    }

    private record CornerUV(Vector3f pos, float u, float v) { }

    /**
     * Четыре угла плавной кромки на грани {@code p}: лента шириной {@link #STRIP}
     * от края, общим с {@code d}, внутрь грани. Вершины выводятся в порядке
     * против часовой стрелки относительно нормали {@code p}, UV сходятся с
     * вершинами (u вдоль свободной оси, v вдоль оси d, 0 — к соседу d).
     */
    private static CornerUV[] stripVertices(Direction p, Direction d) {
        Direction.Axis pa = p.getAxis(), da = d.getAxis(), wa = otherAxis(pa, da);
        float faceOff = isPositive(p) ? 1.0F + EPS : -EPS;
        float dLo = isPositive(d) ? 1.0F - STRIP : 0.0F;
        float dHi = isPositive(d) ? 1.0F : STRIP;
        float vLo = isPositive(d) ? FADE_UV : 0.0F;
        float vHi = isPositive(d) ? 0.0F : FADE_UV;
        float[][] rows = {
                { dLo, 0, vLo, },
                { dLo, 1, vLo, },
                { dHi, 1, vHi, },
                { dHi, 0, vHi, },
        };
        CornerUV[] raw = new CornerUV[4];
        for (int k = 0; k < 4; k++) {
            float dcoord = rows[k][0];
            float wcoord = rows[k][1];
            float[] comp = new float[3];
            comp[pa.ordinal()] = faceOff;
            comp[da.ordinal()] = dcoord;
            comp[wa.ordinal()] = wcoord;
            raw[k] = new CornerUV(new Vector3f(comp[0], comp[1], comp[2]), wcoord, rows[k][2]);
        }
        Vector3f e1 = new Vector3f(raw[1].pos).sub(raw[0].pos);
        Vector3f e2 = new Vector3f(raw[2].pos).sub(raw[0].pos);
        if (e1.cross(e2).dot(vec(p)) < 0) {
            return new CornerUV[]{ raw[0], raw[3], raw[2], raw[1] };
        }
        return raw;
    }

    private void stripQuad(VertexConsumer buffer, Matrix4f matrix, Matrix3f normal,
                           Direction p, Direction d, int packedLight, int packedOverlay) {
        CornerUV[] verts = stripVertices(p, d);
        Vector3f[] pts = new Vector3f[4];
        float[][] uv = new float[4][];
        for (int k = 0; k < 4; k++) {
            pts[k] = verts[k].pos();
            uv[k] = new float[]{ verts[k].u(), verts[k].v() };
        }
        quad(buffer, matrix, normal, pts, p, packedLight, packedOverlay, 1.0F, uv);
    }

    private static void quad(VertexConsumer buffer, Matrix4f matrix, Matrix3f normal,
                             Vector3f[] corners, Direction faceDir, int packedLight, int packedOverlay,
                             float alpha, float[][] uv) {
        float[][] uvTable = uv != null ? uv : new float[][]{
                { 0, 1 }, { 1, 1 }, { 1, 0 }, { 0, 0 } };
        Vector3f n = vec(faceDir);
        for (int i = 0; i < 4; i++) {
            Vector3f c = corners[i];
            buffer.vertex(matrix, c.x(), c.y(), c.z())
                    .color(1.0F, 1.0F, 1.0F, alpha)
                    .uv(uvTable[i][0], uvTable[i][1])
                    .overlayCoords(OverlayTexture.NO_OVERLAY)
                    .uv2(packedLight)
                    .normal(normal, n.x(), n.y(), n.z())
                    .endVertex();
        }
    }
}
