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
 * Псионическая ударная волна (ассет художника, пакет ParticleFXSuite):
 * расходящееся кольцо — «мысленный выброс» нервной сети Улья (кадры _0.._3).
 * Замирает на месте, быстро раскрывается и угасает.
 */
public final class PsychicShockwaveParticle extends TextureSheetParticle {
    private final RandomSource particleRandom = RandomSource.create();
    private final SpriteSet sprites;

    private PsychicShockwaveParticle(ClientLevel level, double x, double y, double z,
                                     double vx, double vy, double vz, SpriteSet sprites) {
        super(level, x, y, z);
        this.sprites = sprites;
        this.xd = 0.0D;
        this.yd = 0.01D;
        this.zd = 0.0D;
        this.gravity = 0.0F;
        this.friction = 1.0F;
        this.hasPhysics = false;
        this.lifetime = 18 + particleRandom.nextInt(6);
        this.quadSize = 0.6F;
        setAlpha(0.85F);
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
        // Кольцо раскрывается за время жизни.
        this.quadSize += 0.16F;
        setSpriteFromAge(sprites);
        setAlpha(Math.max(0.0F, 0.85F * (1.0F - (float) this.age / (float) this.lifetime)));
    }

    public static final class Provider implements ParticleProvider<SimpleParticleType> {
        private final SpriteSet sprites;

        public Provider(SpriteSet sprites) {
            this.sprites = sprites;
        }

        @Override
        public Particle createParticle(SimpleParticleType type, ClientLevel level,
                                       double x, double y, double z, double vx, double vy, double vz) {
            return new PsychicShockwaveParticle(level, x, y, z, vx, vy, vz, sprites);
        }
    }
}
