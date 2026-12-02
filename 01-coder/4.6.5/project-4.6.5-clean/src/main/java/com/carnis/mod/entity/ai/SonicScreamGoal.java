package com.carnis.mod.entity.ai;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;
import java.util.List;

/**
 * Void Resonator: держит 12–16 блоков; раз в 6 с — акустический крик:
 * конус 60° до 12 блоков, 6 урона звуком + Nausea и Darkness на 5 с.
 * Кулдаун 6 с. Атака в ближнем бою остаётся за нейм-атрибутами/мел-э Goal.
 */
public final class SonicScreamGoal extends Goal {
    private static final int COOLDOWN_TICKS = 120;
    private static final double RANGE = 12.0D;
    private static final double CONE_DOT = 0.5D; // 60°
    private final com.carnis.mod.entity.SecondWaveInfectedEntity resonator;
    private int cooldown = 60;

    public SonicScreamGoal(com.carnis.mod.entity.SecondWaveInfectedEntity resonator) {
        this.resonator = resonator;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = resonator.getTarget();
        return target != null && target.isAlive()
                && HiveSwarmCoordinator.validTarget(resonator, target);
    }

    @Override
    public boolean canContinueToUse() {
        return canUse();
    }

    @Override
    public void tick() {
        LivingEntity target = resonator.getTarget();
        if (target == null || !target.isAlive()) return;
        resonator.getLookControl().setLookAt(target, 30.0F, 30.0F);
        double distance = resonator.distanceTo(target);
        if (distance < 10.0D) {
            Vec3 away = resonator.position().subtract(target.position()).normalize();
            resonator.getNavigation().moveTo(resonator.getX() + away.x * 8.0D, resonator.getY(),
                    resonator.getZ() + away.z * 8.0D, 1.1D);
        } else if (distance > 18.0D) {
            resonator.getNavigation().moveTo(target, 0.9D);
        } else {
            resonator.getNavigation().stop();
        }
        if (cooldown > 0) {
            cooldown--;
            return;
        }
        if (distance > RANGE || !resonator.hasLineOfSight(target)) return;
        // Крик по конусу
        Vec3 look = resonator.getLookAngle();
        Vec3 forward = new Vec3(look.x, 0.0D, look.z);
        if (forward.lengthSqr() < 1.0E-8D) return;
        forward = forward.normalize();
        if (!(resonator.level() instanceof ServerLevel server)) return;
        cooldown = COOLDOWN_TICKS;
        resonator.triggerAnim("action", "acoustic_pulse");
        double rangeSqr = RANGE * RANGE;
        List<LivingEntity> caught = server.getEntitiesOfClass(LivingEntity.class,
                resonator.getBoundingBox().inflate(RANGE, RANGE / 2.0D, RANGE),
                candidate -> candidate != resonator && candidate.isAlive()
                        && HiveSwarmCoordinator.validTarget(resonator, candidate));
        for (LivingEntity victim : caught) {
            Vec3 offset = victim.position().subtract(resonator.position());
            double horizontalSqr = offset.x * offset.x + offset.z * offset.z;
            if (horizontalSqr > rangeSqr) continue;
            Vec3 horizontal = new Vec3(offset.x, 0.0D, offset.z).normalize();
            if (forward.dot(horizontal) < CONE_DOT) continue;
            if (!resonator.hasLineOfSight(victim)) continue;
            // Урон звуком как обычная атака моба: тип урона «sonic boom» в 1.20.1
            // без локальной сборки не верифицируется — используем проверенный mobAttack.
            victim.hurt(server.damageSources().mobAttack(resonator), 6.0F);
            victim.addEffect(new MobEffectInstance(MobEffects.CONFUSION, 100, 0));
            victim.addEffect(new MobEffectInstance(MobEffects.DARKNESS, 100, 0));
        }
        server.sendParticles(ParticleTypes.EXPLOSION_EMITTER, resonator.getX(), resonator.getEyeY(), resonator.getZ(),
                1, 0.0D, 0.0D, 0.0D, 0.0D);
        server.playSound(null, resonator.blockPosition(), resonator.screamSound(),
                SoundSource.HOSTILE, 2.0F, 0.55F);
    }
}
