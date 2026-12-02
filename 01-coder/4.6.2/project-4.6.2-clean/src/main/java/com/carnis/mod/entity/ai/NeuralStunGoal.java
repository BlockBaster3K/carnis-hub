package com.carnis.mod.entity.ai;

import com.carnis.mod.init.ModEffects;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

/**
 * Neural Puppeteer: паралич-луч каждые 4 с по цели в 14 блоках с прямой
 * видимостью — PARALYSIS (2.5 с) и тёмные искры вдоль луча.
 */
public final class NeuralStunGoal extends Goal {
    private static final int COOLDOWN_TICKS = 80;
    private static final double RANGE = 14.0D;
    private final net.minecraft.world.entity.Mob puppeteer;
    private int cooldown = 40;

    public NeuralStunGoal(net.minecraft.world.entity.Mob puppeteer) {
        this.puppeteer = puppeteer;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = puppeteer.getTarget();
        return target != null && target.isAlive()
                && HiveSwarmCoordinator.validTarget(puppeteer, target)
                && puppeteer.distanceToSqr(target) <= RANGE * RANGE;
    }

    @Override
    public boolean canContinueToUse() {
        return canUse();
    }

    @Override
    public void tick() {
        LivingEntity target = puppeteer.getTarget();
        if (target == null || !target.isAlive()) return;
        puppeteer.getLookControl().setLookAt(target, 30.0F, 30.0F);
        if (cooldown > 0) {
            cooldown--;
            return;
        }
        if (puppeteer.distanceToSqr(target) > RANGE * RANGE || !puppeteer.hasLineOfSight(target)) return;
        if (!(puppeteer.level() instanceof ServerLevel server)) return;
        cooldown = COOLDOWN_TICKS;
        target.addEffect(new MobEffectInstance(ModEffects.PARALYSIS.get(), 50, 0));
        if (puppeteer instanceof com.carnis.mod.entity.SecondWaveInfectedEntity wave2) {
            wave2.triggerAnim("action", "puppet_channel");
        }
        Vec3 from = puppeteer.getEyePosition();
        Vec3 to = target.getEyePosition().subtract(from);
        int steps = Math.max(2, (int) (to.length() * 1.5D));
        for (int i = 0; i <= steps; i++) {
            Vec3 p = from.add(to.scale(i / (double) steps));
            server.sendParticles(ParticleTypes.REVERSE_PORTAL, p.x, p.y, p.z, 1, 0.02D, 0.02D, 0.02D, 0.0D);
        }
    }
}
