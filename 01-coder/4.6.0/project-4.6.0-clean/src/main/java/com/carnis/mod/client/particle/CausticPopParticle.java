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
 * Каустическая вспышка (ассет художника, пакет ParticleFXSuite):
 * короткий яркий «лоп» — вспышка растворения ткани (кадры _0.._5).
 * Замирает на месте, растёт и гаснет.
 */
public final class CausticPopParticle extends TextureSheetParticle {
    private final RandomSource particleRandom = RandomSource.create();
    private final SpriteSet sprites;
    private final float growth;

    private CausticPopParticle(ClientLevel level, double x, double y, double z,
                               double vx, double vy, double vz, SpriteSet sprites) {
        super(level, x, y, z);
        this.sprites = sprites;
        this.xd = vx;
        this.yd = vy;
        this.zd = vz;
        this.gravity = 0.0F;
        this.friction = 1.0F;
        this.hasPhysics = false;
        this.lifetime = 8 + particleRandom.nextInt(4);
        this.quadSize = 0.28F + particleRandom.nextFloat() * 0.14F;
        this.growth = 0.045F;
        setAlpha(1.0F);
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
        this.quadSize += growth;
        setSpriteFromAge(sprites);
        setAlpha(Math.max(0.0F, 1.0F - (float) this.age / (float) this.lifetime));
    }

    public static final class Provider implements ParticleProvider<SimpleParticleType> {
        private final SpriteSet sprites;

        public Provider(SpriteSet sprites) {
            this.sprites = sprites;
        }

        @Override
        public Particle createParticle(SimpleParticleType type, ClientLevel level,
                                       double x, double y, double z, double vx, double vy, double vz) {
            return new CausticPopParticle(level, x, y, z, vx, vy, vz, sprites);
        }
    }
}
