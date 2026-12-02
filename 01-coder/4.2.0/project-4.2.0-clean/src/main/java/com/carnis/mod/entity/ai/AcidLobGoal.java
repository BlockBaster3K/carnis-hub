package com.carnis.mod.entity.ai;

import com.carnis.mod.entity.AcidLobProjectile;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

/**
 * Навесная кислотная артиллерия (Caustic Polyp / Caustic Spitter):
 * держит дистанцию и бросает желчный заряд по дуге каждые ~4.5 с.
 * Полёт фиксирован — 20 тиков, гравитация снаряда ванильная (0.03).
 */
public final class AcidLobGoal extends Goal {
    private static final int COOLDOWN_TICKS = 90;
    private static final int FLIGHT_TICKS = 20;
    private final com.carnis.mod.entity.SecondWaveInfectedEntity lobber;
    private final double minDistance;
    private final double maxDistance;
    private final String launchAnim;
    private int cooldown = 40;

    public AcidLobGoal(com.carnis.mod.entity.SecondWaveInfectedEntity lobber,
                       double minDistance, double maxDistance, String launchAnim) {
        this.lobber = lobber;
        this.minDistance = minDistance;
        this.maxDistance = maxDistance;
        this.launchAnim = launchAnim;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = lobber.getTarget();
        return target != null && target.isAlive()
                && HiveSwarmCoordinator.validTarget(lobber, target);
    }

    @Override
    public boolean canContinueToUse() {
        return canUse();
    }

    @Override
    public void stop() {
        lobber.getNavigation().stop();
    }

    @Override
    public void tick() {
        LivingEntity target = lobber.getTarget();
        if (target == null || !target.isAlive()) return;
        lobber.getLookControl().setLookAt(target, 30.0F, 30.0F);
        double distance = lobber.distanceTo(target);
        if (distance < minDistance) {
            Vec3 away = lobber.position().subtract(target.position()).normalize();
            lobber.getNavigation().moveTo(lobber.getX() + away.x * 6.0D, lobber.getY(),
                    lobber.getZ() + away.z * 6.0D, 1.05D);
        } else if (distance > maxDistance) {
            lobber.getNavigation().moveTo(target, 0.9D);
        } else {
            lobber.getNavigation().stop();
        }
        if (cooldown > 0) {
            cooldown--;
            return;
        }
        if (!lobber.hasLineOfSight(target)) return;
        if (!(lobber.level() instanceof ServerLevel server)) return;
        lobber.triggerAnim("action", launchAnim);
        lobber.swing(net.minecraft.world.InteractionHand.MAIN_HAND);
        AcidLobProjectile projectile = new AcidLobProjectile(server, lobber);
        double dx = target.getX() - lobber.getX();
        double dy = target.getY(0.5D) - projectile.getY();
        double dz = target.getZ() - lobber.getZ();
        double horizontal = Math.sqrt(dx * dx + dz * dz);
        double gravity = 0.03D; // ThrowableItemProjectile#getGravity
        // Дальность за FLIGHT_TICKS: горизонтальная составляющая + дуга с учётом гравитации.
        double velocityXZ = horizontal / FLIGHT_TICKS;
        // v*t = dy + (g * t^2) / 2  →  v = (dy + g*t^2/2) / t
        double velocityY = (dy + (gravity * FLIGHT_TICKS * FLIGHT_TICKS) / 2.0D) / FLIGHT_TICKS;
        double scale = horizontal > 1.0E-4D ? velocityXZ / horizontal : 0.0D;
        projectile.setPos(projectile.getX(), projectile.getY() + 0.5D, projectile.getZ());
        projectile.setDeltaMovement(dx * scale, velocityY, dz * scale);
        server.addFreshEntity(projectile);
        cooldown = COOLDOWN_TICKS;
    }
}
