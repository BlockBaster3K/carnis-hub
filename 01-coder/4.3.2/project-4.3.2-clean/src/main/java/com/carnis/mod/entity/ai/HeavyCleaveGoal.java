package com.carnis.mod.entity.ai;

import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;
import java.util.List;

/**
 * Grave Cleaver: телеграф 0.5 с и фронтальный взмах на ~4 блока (120°).
 * Попадание по блокирующему плечу ломает щит (5 с перезарядка) и
 * даёт жертве короткое замедление (микро-стан). Кулдаун 1.5 с.
 */
public final class HeavyCleaveGoal extends Goal {
    private static final int WINDUP_TICKS = 10;
    private static final int COOLDOWN_TICKS = 30;
    private static final String LAST_CLEAVE_AT = "carnis:heavy_cleave_at";
    private static final double REACH = 4.0D;
    private final com.carnis.mod.entity.SecondWaveInfectedEntity cleaver;
    private int windup = -1;

    public HeavyCleaveGoal(com.carnis.mod.entity.SecondWaveInfectedEntity cleaver) {
        this.cleaver = cleaver;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = cleaver.getTarget();
        return target != null && target.isAlive()
                && cleaver.level().getGameTime() - cleaver.getPersistentData().getLong(LAST_CLEAVE_AT) >= COOLDOWN_TICKS
                && HiveSwarmCoordinator.validTarget(cleaver, target)
                && cleaver.distanceToSqr(target) <= (REACH + 1.0D) * (REACH + 1.0D);
    }

    @Override
    public boolean canContinueToUse() {
        return windup >= 0 || canUse();
    }

    @Override
    public void start() {
        LivingEntity target = cleaver.getTarget();
        if (target != null) cleaver.getLookControl().setLookAt(target, 30.0F, 30.0F);
        windup = WINDUP_TICKS;
        cleaver.getNavigation().stop();
        cleaver.triggerAnim("action", "overhead_cleave");
    }

    @Override
    public void stop() {
        windup = -1;
    }

    @Override
    public void tick() {
        LivingEntity target = cleaver.getTarget();
        if (target == null || !target.isAlive()) {
            windup = -1;
            return;
        }
        cleaver.getLookControl().setLookAt(target, 30.0F, 30.0F);
        if (windup > 0) {
            windup--;
            if (windup == 0) strike();
            return;
        }
        cleaver.getNavigation().stop();
    }

    private void strike() {
        Vec3 look = cleaver.getLookAngle();
        Vec3 forward = new Vec3(look.x, 0.0D, look.z);
        if (forward.lengthSqr() < 1.0E-8D) {
            forward = new Vec3(-Math.sin(Math.toRadians(cleaver.getYRot())), 0.0D,
                    Math.cos(Math.toRadians(cleaver.getYRot())));
        } else {
            forward = forward.normalize();
        }
        Vec3 fwd = forward;
        AABB area = cleaver.getBoundingBox().inflate(REACH, 1.5D, REACH);
        List<LivingEntity> victims = cleaver.level().getEntitiesOfClass(LivingEntity.class, area,
                candidate -> candidate != cleaver && candidate.isAlive()
                        && HiveSwarmCoordinator.validTarget(cleaver, candidate)
                        && cleaver.distanceToSqr(candidate) <= (REACH + candidate.getBbWidth() * 0.5D)
                        * (REACH + candidate.getBbWidth() * 0.5D)
                        && cleaver.hasLineOfSight(candidate));
        for (LivingEntity victim : victims) {
            Vec3 offset = victim.position().subtract(cleaver.position());
            Vec3 horizontal = new Vec3(offset.x, 0.0D, offset.z);
            if (horizontal.lengthSqr() > 1.0E-8D && fwd.dot(horizontal.normalize()) < 0.1D) continue;
            victim.hurt(cleaver.damageSources().mobAttack(cleaver), 12.0F);
            victim.addEffect(new net.minecraft.world.effect.MobEffectInstance(
                    net.minecraft.world.effect.MobEffects.MOVEMENT_SLOWDOWN, 30, 1));
            if (victim instanceof Player player && player.isBlocking()) {
                player.getCooldowns().addCooldown(Items.SHIELD, 100);
                player.stopUsingItem();
            }
        }
        cleaver.swing(InteractionHand.MAIN_HAND);
        cleaver.getPersistentData().putLong(LAST_CLEAVE_AT, cleaver.level().getGameTime());
        windup = -1;
    }
}
