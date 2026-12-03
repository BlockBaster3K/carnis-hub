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
 * Брызги биомассы (ассет художника, пакет ParticleFXSuite):
 * короткий веер капель при срыве ткани/мутации — летит по дуге и
 * оседает (кадры _0.._3). Используется всплеском при рождении Споровика.
 */
public final class BioSplatterParticle extends TextureSheetParticle {
    private final RandomSource particleRandom = RandomSource.create();
    private final SpriteSet sprites;

    private BioSplatterParticle(ClientLevel level, double x, double y, double z,
                                double vx, double vy, double vz, SpriteSet sprites) {
        super(level, x, y, z);
        this.sprites = sprites;
        this.xd = vx * 1.6D;
        this.yd = Math.abs(vy) * 0.8D + 0.08D;
        this.zd = vz * 1.6D;
        this.gravity = 0.55F;
        this.friction = 0.97F;
        this.hasPhysics = true;
        this.lifetime = 16 + particleRandom.nextInt(10);
        this.quadSize = 0.18F + particleRandom.nextFloat() * 0.14F;
        setAlpha(0.95F);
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
        setSpriteFromAge(sprites);
        // Быстрые капли гаснут к концу полёта.
        if (this.age > this.lifetime - 5) {
            setAlpha(Math.max(0.0F, 0.95F * (this.lifetime - this.age) / 5.0F));
        }
    }

    public static final class Provider implements ParticleProvider<SimpleParticleType> {
        private final SpriteSet sprites;

        public Provider(SpriteSet sprites) {
            this.sprites = sprites;
        }

        @Override
        public Particle createParticle(SimpleParticleType type, ClientLevel level,
                                       double x, double y, double z, double vx, double vy, double vz) {
            return new BioSplatterParticle(level, x, y, z, vx, vy, vz, sprites);
        }
    }
}
