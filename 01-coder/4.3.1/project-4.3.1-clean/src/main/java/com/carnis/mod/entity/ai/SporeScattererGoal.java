package com.carnis.mod.entity.ai;

import com.carnis.mod.entity.SporePelletEntity;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

/**
 * Spore Scatterer: держит 6–10 блоков; каждые 4 с выплёвывает веер
 * из 5 спор (±20°) с отдачей blast. Полёт почти по прямой.
 */
public final class SporeScattererGoal extends Goal {
    private static final int COOLDOWN_TICKS = 80;
    private static final int PELLETS = 5;
    private static final double SPREAD_DEGREES = 20.0D;
    private final com.carnis.mod.entity.SecondWaveInfectedEntity scatterer;
    private int cooldown = 30;

    public SporeScattererGoal(com.carnis.mod.entity.SecondWaveInfectedEntity scatterer) {
        this.scatterer = scatterer;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = scatterer.getTarget();
        return target != null && target.isAlive()
                && HiveSwarmCoordinator.validTarget(scatterer, target);
    }

    @Override
    public boolean canContinueToUse() {
        return canUse();
    }

    @Override
    public void stop() {
        scatterer.getNavigation().stop();
    }

    @Override
    public void tick() {
        LivingEntity target = scatterer.getTarget();
        if (target == null || !target.isAlive()) return;
        scatterer.getLookControl().setLookAt(target, 30.0F, 30.0F);
        double distance = scatterer.distanceTo(target);
        if (distance < 6.0D) {
            Vec3 away = scatterer.position().subtract(target.position()).normalize();
            scatterer.getNavigation().moveTo(scatterer.getX() + away.x * 6.0D, scatterer.getY(),
                    scatterer.getZ() + away.z * 6.0D, 1.15D);
        } else if (distance > 10.0D) {
            scatterer.getNavigation().moveTo(target, 0.9D);
        } else {
            scatterer.getNavigation().stop();
        }
        if (cooldown > 0) {
            cooldown--;
            return;
        }
        if (!scatterer.hasLineOfSight(target)) return;
        if (!(scatterer.level() instanceof ServerLevel server)) return;
        scatterer.triggerAnim("action", "scatter_blast");
        scatterer.swing(net.minecraft.world.InteractionHand.MAIN_HAND);
        Vec3 direction = target.getEyePosition().subtract(scatterer.getEyePosition()).normalize();
        for (int i = 0; i < PELLETS; i++) {
            double degrees = (i - (PELLETS - 1) / 2.0D) * (SPREAD_DEGREES * 2.0D / PELLETS);
            double radians = Math.toRadians(degrees);
            double cos = Math.cos(radians), sin = Math.sin(radians);
            Vec3 rotated = new Vec3(direction.x * cos - direction.z * sin, direction.y,
                    direction.x * sin + direction.z * cos);
            SporePelletEntity pellet = new SporePelletEntity(server, scatterer);
            pellet.shoot(rotated.x, rotated.y, rotated.z, 1.6F, 1.0F);
            pellet.setPos(scatterer.getX(), scatterer.getEyeY() - 0.1D, scatterer.getZ());
            server.addFreshEntity(pellet);
        }
        cooldown = COOLDOWN_TICKS;
    }
}
