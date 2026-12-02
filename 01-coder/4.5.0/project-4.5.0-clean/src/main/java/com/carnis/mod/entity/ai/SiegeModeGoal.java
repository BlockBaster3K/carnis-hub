package com.carnis.mod.entity.ai;

import com.carnis.mod.entity.BoneNeedleProjectile;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

/**
 * Spined Siege Borer, «закопка»: пока цель дальше 15 блоков — равагер-B
 * держится на месте (входящий урон режется вдвое, см. hurt() в сущности)
 * и раз в 0.8 с выпускает залп из 3 игл (разброс ±6°). Близко — раскапывается.
 */
public final class SiegeModeGoal extends Goal {
    private static final int VOLLEY_COOLDOWN_TICKS = 16;
    private static final double TRIGGER_RANGE = 15.0D;
    private static final double BREAK_RANGE = 12.0D;
    private static final double FIRE_MAX = 24.0D;
    private final com.carnis.mod.entity.SecondWaveInfectedEntity borer;
    private int volleyCooldown;

    public SiegeModeGoal(com.carnis.mod.entity.SecondWaveInfectedEntity borer) {
        this.borer = borer;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = borer.getTarget();
        return target != null && target.isAlive()
                && HiveSwarmCoordinator.validTarget(borer, target)
                && borer.distanceToSqr(target) >= TRIGGER_RANGE * TRIGGER_RANGE;
    }

    @Override
    public boolean canContinueToUse() {
        LivingEntity target = borer.getTarget();
        return target != null && target.isAlive()
                && HiveSwarmCoordinator.validTarget(borer, target)
                && borer.distanceToSqr(target) > BREAK_RANGE * BREAK_RANGE;
    }

    @Override
    public void start() {
        borer.getNavigation().stop();
        borer.triggerAnim("action", "siege_brace");
    }

    @Override
    public void stop() {
        borer.getNavigation().stop();
    }

    @Override
    public void tick() {
        LivingEntity target = borer.getTarget();
        if (target == null || !target.isAlive()) return;
        borer.getLookControl().setLookAt(target, 25.0F, 25.0F);
        borer.getNavigation().stop();
        if (volleyCooldown > 0) {
            volleyCooldown--;
            return;
        }
        if (borer.distanceToSqr(target) > FIRE_MAX * FIRE_MAX || !borer.hasLineOfSight(target)) return;
        if (!(borer.level() instanceof ServerLevel server)) return;
        borer.triggerAnim("action", "volley_fire");
        for (int i = -1; i <= 1; i++) {
            BoneNeedleProjectile needle = new BoneNeedleProjectile(server, borer);
            Vec3 aim = target.getEyePosition().subtract(borer.getEyePosition()).normalize();
            double radians = Math.toRadians(i * 6.0D);
            double cos = Math.cos(radians), sin = Math.sin(radians);
            double x = aim.x * cos - aim.z * sin;
            double z = aim.x * sin + aim.z * cos;
            needle.shoot(x, aim.y, z, 3.4F, 0.7F);
            needle.setPos(borer.getX(), borer.getEyeY() - 0.2D, borer.getZ());
            server.addFreshEntity(needle);
        }
        borer.swing(InteractionHand.MAIN_HAND);
        volleyCooldown = VOLLEY_COOLDOWN_TICKS;
    }
}
