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
 * Дрейфующая спора из жерла Спорового Исполина (4.4.0): яркое циан-зерно,
 * вяло кружится и опускается вниз, как пыльца над куполом.
 */
public final class SporeDriftParticle extends TextureSheetParticle {
    private final RandomSource particleRandom = RandomSource.create();
    private final SpriteSet sprites;
    private final float phase;
    private int ticks;

    private SporeDriftParticle(ClientLevel level, double x, double y, double z,
                               double vx, double vy, double vz, SpriteSet sprites) {
        super(level, x, y, z);
        this.phase = particleRandom.nextFloat() * ((float) Math.PI * 2.0F);
        this.xd = vx;
        this.yd = vy;
        this.zd = vz;
        this.gravity = 0.0006F;
        this.friction = 0.98F;
        this.hasPhysics = false;
        this.lifetime = 80 + particleRandom.nextInt(30);
        this.quadSize = 0.14F + particleRandom.nextFloat() * 0.08F;
        this.sprites = sprites;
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
        ticks++;
        // Медленная синусоида по горизонтали — спора не падает, а реет.
        this.xd += Math.sin(ticks * 0.16D + phase) * 0.0009D;
        this.zd += Math.cos(ticks * 0.14D + phase) * 0.0009D;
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
            return new SporeDriftParticle(level, x, y, z, vx, vy, vz, sprites);
        }
    }
}
