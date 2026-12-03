package com.carnis.mod.entity.ai;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;

import java.util.EnumSet;
import java.util.List;

/**
 * Miasma Incubator, вдоха-выдоха волна: раз в 6 с травит всех не-ульянцев
 * в радиусе 5 блоков — Poison II (5 с) и Wither I (3 с).
 */
public final class VentMiasmaGoal extends Goal {
    private static final int COOLDOWN_TICKS = 120;
    private static final double RADIUS = 5.0D;
    private final net.minecraft.world.entity.Mob incubator;
    private int cooldown = 60;

    public VentMiasmaGoal(net.minecraft.world.entity.Mob incubator) {
        this.incubator = incubator;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        return incubator.getTarget() != null && incubator.getTarget().isAlive()
                && HiveSwarmCoordinator.validTarget(incubator, incubator.getTarget());
    }

    @Override
    public boolean canContinueToUse() {
        return canUse();
    }

    @Override
    public void tick() {
        LivingEntity target = incubator.getTarget();
        if (target == null || !target.isAlive()) return;
        incubator.getLookControl().setLookAt(target, 20.0F, 20.0F);
        if (cooldown > 0) {
            cooldown--;
            return;
        }
        if (!(incubator.level() instanceof ServerLevel server)) return;
        double radiusSqr = RADIUS * RADIUS;
        List<LivingEntity> caught = server.getEntitiesOfClass(LivingEntity.class,
                incubator.getBoundingBox().inflate(RADIUS),
                candidate -> candidate != incubator && candidate.isAlive()
                        && !com.carnis.mod.block.NeuralMossBlock.isHive(candidate)
                        && candidate.distanceToSqr(incubator) <= radiusSqr);
        if (caught.isEmpty()) return;
        cooldown = COOLDOWN_TICKS;
        for (LivingEntity victim : caught) {
            victim.addEffect(new MobEffectInstance(MobEffects.POISON, 100, 1));
            victim.addEffect(new MobEffectInstance(MobEffects.WITHER, 60, 0));
        }
        if (incubator instanceof com.carnis.mod.entity.SecondWaveInfectedEntity wave2) {
            wave2.triggerAnim("action", "vent_miasma");
        }
        server.sendParticles(ParticleTypes.WITCH, incubator.getX(), incubator.getY(0.6D), incubator.getZ(),
                26, RADIUS * 0.5D, 0.6D, RADIUS * 0.5D, 0.01D);
    }
}
