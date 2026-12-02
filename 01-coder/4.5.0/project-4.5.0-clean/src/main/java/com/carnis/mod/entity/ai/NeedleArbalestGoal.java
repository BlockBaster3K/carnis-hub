package com.carnis.mod.entity.ai;

import com.carnis.mod.entity.BoneNeedleProjectile;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

/**
 * Needle Arbalest: снайпер — держится на 6+ блоках (прижимается ближе 6,
 * сближается дальше 28), заряд 1.2 с (aim_charge), затем выстрел иглой
 * с минимальной погрешностью (shoot_recoil). Кулдаун 2.5 с.
 */
public final class NeedleArbalestGoal extends Goal {
    private static final double RETREAT_DISTANCE = 6.0D;
    private static final double FIRE_MAX_DISTANCE = 28.0D;
    private static final int CHARGE_TICKS = 24;
    private static final int COOLDOWN_TICKS = 50;
    private final com.carnis.mod.entity.SecondWaveInfectedEntity arbalest;
    private int chargeTicks;
    private int cooldown;

    public NeedleArbalestGoal(com.carnis.mod.entity.SecondWaveInfectedEntity arbalest) {
        this.arbalest = arbalest;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = arbalest.getTarget();
        return target != null && target.isAlive()
                && HiveSwarmCoordinator.validTarget(arbalest, target);
    }

    @Override
    public boolean canContinueToUse() {
        return canUse();
    }

    @Override
    public void start() {
        chargeTicks = 0;
        cooldown = 0;
    }

    @Override
    public void stop() {
        arbalest.getNavigation().stop();
        chargeTicks = 0;
    }

    @Override
    public void tick() {
        LivingEntity target = arbalest.getTarget();
        if (target == null || !target.isAlive()) return;
        arbalest.getLookControl().setLookAt(target, 30.0F, 30.0F);
        double distance = arbalest.distanceTo(target);
        if (distance < RETREAT_DISTANCE) {
            Vec3 away = arbalest.position().subtract(target.position()).normalize();
            arbalest.getNavigation().moveTo(arbalest.getX() + away.x * 8.0D, arbalest.getY(),
                    arbalest.getZ() + away.z * 8.0D, 1.35D);
            chargeTicks = 0;
            return;
        }
        if (distance > FIRE_MAX_DISTANCE) {
            arbalest.getNavigation().moveTo(target, 1.0D);
            chargeTicks = 0;
            return;
        }
        arbalest.getNavigation().stop();
        if (!arbalest.hasLineOfSight(target)) {
            chargeTicks = 0;
            return;
        }
        if (cooldown > 0) {
            cooldown--;
            return;
        }
        if (chargeTicks == 0) {
            arbalest.triggerAnim("action", "aim_charge");
        }
        if (++chargeTicks < CHARGE_TICKS) return;
        fire(target);
        chargeTicks = 0;
        cooldown = COOLDOWN_TICKS;
    }

    private void fire(LivingEntity target) {
        if (!(arbalest.level() instanceof ServerLevel server)) return;
        arbalest.triggerAnim("action", "shoot_recoil");
        arbalest.swing(net.minecraft.world.InteractionHand.MAIN_HAND);
        BoneNeedleProjectile needle = new BoneNeedleProjectile(server, arbalest);
        Vec3 aim = target.getEyePosition().subtract(arbalest.getEyePosition()).normalize();
        needle.shoot(aim.x, aim.y, aim.z, 3.2F, 0.5F);
        needle.setPos(arbalest.getX(), arbalest.getEyeY() - 0.1D, arbalest.getZ());
        server.addFreshEntity(needle);
    }
}
