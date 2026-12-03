package com.carnis.mod.entity.ai;

import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

/**
 * Twin Reaver: зигзаг-фланг — боковой прыжок в обхват цели (чередование
 * сторон). Кулдаун 5 с через метку в persistent data. После приземления —
 * двойной взмах базового melee-goal.
 */
public final class FlurryLeapGoal extends Goal {
    private static final int COOLDOWN_TICKS = 100;
    private static final String LAST_LEAP_AT = "carnis:flurry_leap_at";
    private static final String FLANK_SIDE = "carnis:flurry_flank_side";
    private static final float LEAP_UP = 0.42F;
    private final com.carnis.mod.entity.SecondWaveInfectedEntity reaver;

    public FlurryLeapGoal(com.carnis.mod.entity.SecondWaveInfectedEntity reaver) {
        this.reaver = reaver;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK, Flag.JUMP));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = reaver.getTarget();
        if (target == null || !target.isAlive() || !reaver.onGround()) return false;
        if (!HiveSwarmCoordinator.validTarget(reaver, target)) return false;
        double distanceSqr = reaver.distanceToSqr(target);
        return distanceSqr >= 9.0D && distanceSqr <= 49.0D
                && reaver.level().getGameTime() - reaver.getPersistentData().getLong(LAST_LEAP_AT) >= COOLDOWN_TICKS;
    }

    @Override
    public boolean canContinueToUse() {
        return false;
    }

    @Override
    public void start() {
        LivingEntity target = reaver.getTarget();
        if (target == null) return;
        Vec3 delta = target.position().subtract(reaver.position());
        double horizontal = Math.sqrt(delta.x * delta.x + delta.z * delta.z);
        if (horizontal < 1.0E-4D) return;
        // Перпендикуляр к направлению на цель: обхватываем с фланга, сторона чередуется.
        double perpX = -delta.z / horizontal;
        double perpZ = delta.x / horizontal;
        boolean sideRight = reaver.getPersistentData().getBoolean(FLANK_SIDE);
        reaver.getPersistentData().putBoolean(FLANK_SIDE, !sideRight);
        double side = sideRight ? 1.0D : -1.0D;
        double toward = 0.75D;
        double velocityX = (delta.x / horizontal) * toward + perpX * side * 0.65D;
        double velocityZ = (delta.z / horizontal) * toward + perpZ * side * 0.65D;
        double length = Math.sqrt(velocityX * velocityX + velocityZ * velocityZ);
        double speed = 1.25D / Math.max(length, 1.0E-4D);
        reaver.setDeltaMovement(velocityX * speed, LEAP_UP, velocityZ * speed);
        reaver.getLookControl().setLookAt(target, 30.0F, 30.0F);
        reaver.swing(InteractionHand.MAIN_HAND);
        reaver.getPersistentData().putLong(LAST_LEAP_AT, reaver.level().getGameTime());
    }

    @Override
    public void stop() {
        reaver.getNavigation().stop();
    }
}
