package com.carnis.mod.client.particle;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.Particle;
import net.minecraft.client.particle.ParticleProvider;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.SpriteSet;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraft.util.RandomSource;

/**
 * Пузырь желудочной кислоты (ассет художника, пакет ParticleFXSuite):
 * всплывает из жидкости, слегка дрожит и лопается (кадры _0.._5).
 * Полупрозрачный, fullbright — читается в тёмном Улье.
 */
public final class AcidBubbleParticle extends TextureSheetParticle {
    private final RandomSource particleRandom = RandomSource.create();
    private final SpriteSet sprites;
    private final float phase;
    private int ticks;

    private AcidBubbleParticle(ClientLevel level, double x, double y, double z,
                               double vx, double vy, double vz, SpriteSet sprites) {
        super(level, x, y, z);
        this.sprites = sprites;
        this.phase = particleRandom.nextFloat() * ((float) Math.PI * 2.0F);
        this.xd = vx;
        this.yd = Math.abs(vy) + 0.02D;
        this.zd = vz;
        this.gravity = -0.012F; // плавучесть: пузырь идёт вверх
        this.friction = 0.96F;
        this.hasPhysics = false;
        this.lifetime = 34 + particleRandom.nextInt(14);
        this.quadSize = 0.16F + particleRandom.nextFloat() * 0.14F;
        setAlpha(0.9F);
        setSpriteFromAge(sprites);
    }

    @Override
    public int getLightColor(float partialTick) {
        return 0xF000F0;
    }

    @Override
    public ParticleRenderType getRenderType() {
        return ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
    }

    @Override
    public void tick() {
        super.tick();
        ticks++;
        this.xd += Math.sin(ticks * 0.25D + phase) * 0.0012D;
        this.zd += Math.cos(ticks * 0.21D + phase) * 0.0012D;
        setSpriteFromAge(sprites);
    }

    public static final class Provider implements ParticleProvider<SimpleParticleType> {
        private final SpriteSet sprites;

        public Provider(SpriteSet sprites) {
            this.sprites = sprites;
        }

        @Override
        public Particle createParticle(SimpleParticleType type, ClientLevel level,
                                       double x, double y, double z, double vx, double vy, double vz) {
            return new AcidBubbleParticle(level, x, y, z, vx, vy, vz, sprites);
        }
    }
}
