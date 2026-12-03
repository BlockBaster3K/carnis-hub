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
 * Искра синапса (ассет художника, пакет ParticleFXSuite):
 * короткая яркая дуга нервного импульса (кадры _0.._3). Летит по небольшой
 * дуге с лёгким горизонтальным дрожанием, быстро гаснет.
 */
public final class SynapseSparkParticle extends TextureSheetParticle {
    private final RandomSource particleRandom = RandomSource.create();
    private final SpriteSet sprites;
    private final float phase;
    private int ticks;

    private SynapseSparkParticle(ClientLevel level, double x, double y, double z,
                                 double vx, double vy, double vz, SpriteSet sprites) {
        super(level, x, y, z);
        this.sprites = sprites;
        this.phase = particleRandom.nextFloat() * ((float) Math.PI * 2.0F);
        this.xd = vx;
        this.yd = Math.abs(vy) + 0.03D;
        this.zd = vz;
        this.gravity = 0.06F;
        this.friction = 0.94F;
        this.hasPhysics = false;
        this.lifetime = 18 + particleRandom.nextInt(8);
        this.quadSize = 0.09F + particleRandom.nextFloat() * 0.06F;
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
        ticks++;
        this.xd += Math.sin(ticks * 0.4D + phase) * 0.0015D;
        this.zd += Math.cos(ticks * 0.36D + phase) * 0.0015D;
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
            return new SynapseSparkParticle(level, x, y, z, vx, vy, vz, sprites);
        }
    }
}
