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
 * Миазма из жерла Спорового Исполина (4.4.0): крупная полупрозрачная туча,
 * медленно поднимается и тает, не вспышкой, а долгим выдохом.
 */
public final class MiasmaCloudParticle extends TextureSheetParticle {
    private final RandomSource particleRandom = RandomSource.create();
    private final int maxAge;
    private final SpriteSet sprites;
    private int ticks;

    private MiasmaCloudParticle(ClientLevel level, double x, double y, double z,
                                double vx, double vy, double vz, SpriteSet sprites) {
        super(level, x, y, z);
        this.xd = vx;
        this.yd = vy;
        this.zd = vz;
        this.gravity = 0.0F;
        this.friction = 0.99F;
        this.hasPhysics = false;
        this.maxAge = 46 + particleRandom.nextInt(18);
        this.lifetime = maxAge;
        this.quadSize = 0.55F + particleRandom.nextFloat() * 0.3F;
        this.sprites = sprites;
        setAlpha(0.6F);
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
        if (ticks > maxAge - 12) {
            // Тающее растворение к концу жизни.
            setAlpha(Math.max(0.0F, 0.6F * (maxAge - ticks) / 12.0F));
        }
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
            return new MiasmaCloudParticle(level, x, y, z, vx, vy, vz, sprites);
        }
    }
}
