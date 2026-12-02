package com.carnis.mod.entity.ai;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

/**
 * Ocular Gazer: луч в упор (4–15 блоков, нужна прямая видимость),
 * 3 урона магией каждые 0.5 с. В остальном стэнс-офф — сам не подходит.
 */
public final class PsychicBeamGoal extends Goal {
    private static final int SHOT_INTERVAL = 10;
    private static final double MIN_RANGE = 4.0D;
    private static final double MAX_RANGE = 15.0D;
    private final com.carnis.mod.entity.SecondWaveInfectedEntity gazer;
    private int shotTimer;

    public PsychicBeamGoal(com.carnis.mod.entity.SecondWaveInfectedEntity gazer) {
        this.gazer = gazer;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = gazer.getTarget();
        return target != null && target.isAlive()
                && HiveSwarmCoordinator.validTarget(gazer, target);
    }

    @Override
    public boolean canContinueToUse() {
        return canUse();
    }

    @Override
    public void stop() {
        gazer.getNavigation().stop();
        shotTimer = 0;
    }

    @Override
    public void tick() {
        LivingEntity target = gazer.getTarget();
        if (target == null || !target.isAlive()) return;
        gazer.getLookControl().setLookAt(target, 30.0F, 30.0F);
        double distance = gazer.distanceTo(target);
        if (distance < MIN_RANGE - 1.0D) {
            Vec3 away = gazer.position().subtract(target.position()).normalize();
            gazer.getNavigation().moveTo(gazer.getX() + away.x * 5.0D, gazer.getY(),
                    gazer.getZ() + away.z * 5.0D, 1.0D);
        } else if (distance > MAX_RANGE) {
            gazer.getNavigation().moveTo(target, 0.8D);
        } else {
            gazer.getNavigation().stop();
        }
        if (shotTimer > 0) shotTimer--;
        if (shotTimer > 0 || distance < MIN_RANGE || distance > MAX_RANGE
                || !gazer.hasLineOfSight(target)) return;
        shotTimer = SHOT_INTERVAL;
        if (!(gazer.level() instanceof ServerLevel server)) return;
        target.hurt(server.damageSources().magic(), 3.0F);
        Vec3 from = gazer.getEyePosition();
        Vec3 to = target.getEyePosition().subtract(from);
        int steps = Math.max(2, (int) (to.length() * 2.0D));
        for (int i = 0; i <= steps; i++) {
            Vec3 p = from.add(to.scale(i / (double) steps));
            server.sendParticles(ParticleTypes.ENCHANT, p.x, p.y, p.z, 1, 0.0D, 0.0D, 0.0D, 0.0D);
        }
        gazer.triggerAnim("action", "gaze_attack");
    }
}
