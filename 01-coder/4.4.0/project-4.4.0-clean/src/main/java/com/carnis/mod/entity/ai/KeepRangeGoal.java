package com.carnis.mod.entity.ai;

import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

/**
 * Держит дистанцию до цели: ближе min — отступает, дальше max — сближается,
 * между — стоит и стреляет/кастует. Используется осадными и кастерскими
 * редакциями B (слизень-полип, ведьма-плеватель, кукловод, борец).
 */
public final class KeepRangeGoal extends Goal {
    private final Mob mob;
    private final double minDistance;
    private final double maxDistance;
    private final double speed;

    public KeepRangeGoal(Mob mob, double minDistance, double maxDistance, double speed) {
        this.mob = mob;
        this.minDistance = minDistance;
        this.maxDistance = maxDistance;
        this.speed = speed;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        net.minecraft.world.entity.LivingEntity target = mob.getTarget();
        return target != null && target.isAlive()
                && HiveSwarmCoordinator.validTarget(mob, target);
    }

    @Override
    public boolean canContinueToUse() {
        return canUse();
    }

    @Override
    public void stop() {
        mob.getNavigation().stop();
    }

    @Override
    public void tick() {
        net.minecraft.world.entity.LivingEntity target = mob.getTarget();
        if (target == null || !target.isAlive()) return;
        mob.getLookControl().setLookAt(target, 30.0F, 30.0F);
        double distance = mob.distanceTo(target);
        if (distance < minDistance) {
            Vec3 away = mob.position().subtract(target.position()).normalize();
            mob.getNavigation().moveTo(mob.getX() + away.x * 8.0D, mob.getY(),
                    mob.getZ() + away.z * 8.0D, speed * 1.25D);
        } else if (distance > maxDistance) {
            mob.getNavigation().moveTo(target, speed);
        } else {
            mob.getNavigation().stop();
        }
    }
}
