package com.carnis.mod.client.renderer;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.Mth;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.block.entity.BlockEntity;
import java.util.Map;
import java.util.WeakHashMap;

/** Visual opacity only; never changes the world's light engine. */
public final class GlowLight {
    private record Sample(long bucket, int block, int sky, int self) { }
    private static final Map<BlockEntity, Sample> CACHE = new WeakHashMap<>();
    private GlowLight() { }
    public static void clear() { CACHE.clear(); }
    public static float alpha(BlockEntity be, float partialTick) {
        Level level = be.getLevel();
        if (!(level instanceof ClientLevel client)) return 1.0F;
        BlockPos pos = be.getBlockPos();
        long bucket = level.getGameTime() / 8;
        Sample sample = CACHE.get(be);
        if (sample == null || sample.bucket() != bucket) {
            int block = 0, sky = 0;
            for (Direction side : Direction.values()) {
                BlockPos adjacent = pos.relative(side);
                if (level.isOutsideBuildHeight(adjacent) || !level.hasChunkAt(adjacent)) continue;
                block = Math.max(block, level.getBrightness(LightLayer.BLOCK, adjacent));
                sky = Math.max(sky, level.getBrightness(LightLayer.SKY, adjacent));
            }
            sample = new Sample(bucket, block, sky, Math.max(0, be.getBlockState().getLightEmission() - 1));
            CACHE.put(be, sample);
        }
        float block = Math.max(0, sample.block() - sample.self());
        float sky = sample.sky() * client.getSkyDarken(partialTick);
        return Mth.clamp(1.0F - Math.max(block, sky) / 15.0F, 0.0F, 1.0F);
    }
}
