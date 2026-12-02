package com.carnis.mod.entity.ai;

import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

/**
 * Rift Stalker: рывок-прыжок с 3–8 блоков; при касании цели накладывает
 * Slowness IV на 1.5 с. Кулдаун 2.5 с через метку в persistent data.
 */
public final class RiftPounceGoal extends Goal {
    private static final int COOLDOWN_TICKS = 50;
    private static final String LAST_POUNCE_AT = "carnis:rift_pounce_at";
    private final com.carnis.mod.entity.SecondWaveInfectedEntity stalker;
    private int pounceTicks = -1;

    public RiftPounceGoal(com.carnis.mod.entity.SecondWaveInfectedEntity stalker) {
        this.stalker = stalker;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK, Flag.JUMP));
    }

    private long lastPounceAt() {
        return stalker.getPersistentData().getLong(LAST_POUNCE_AT);
    }

    @Override
    public boolean canUse() {
        LivingEntity target = stalker.getTarget();
        if (target == null || !target.isAlive() || pounceTicks >= 0) return false;
        double distanceSqr = stalker.distanceToSqr(target);
        return stalker.onGround() && !stalker.isInWater()
                && HiveSwarmCoordinator.validTarget(stalker, target)
                && stalker.level().getGameTime() - lastPounceAt() >= COOLDOWN_TICKS
                && distanceSqr >= 9.0D && distanceSqr <= 64.0D;
    }

    @Override
    public boolean canContinueToUse() {
        return pounceTicks >= 0 || canUse();
    }

    @Override
    public void start() {
        LivingEntity target = stalker.getTarget();
        if (target == null) return;
        Vec3 delta = target.position().subtract(stalker.position());
        double horizontal = Math.sqrt(delta.x * delta.x + delta.z * delta.z);
        if (horizontal < 1.0E-4D) return;
        double speed = 1.35D;
        stalker.setDeltaMovement(delta.x / horizontal * speed, 0.42D, delta.z / horizontal * speed);
        stalker.getLookControl().setLookAt(target, 30.0F, 30.0F);
        stalker.swing(InteractionHand.MAIN_HAND);
        stalker.getPersistentData().putLong(LAST_POUNCE_AT, stalker.level().getGameTime());
        pounceTicks = 30;
    }

    @Override
    public void stop() {
        pounceTicks = -1;
    }

    @Override
    public void tick() {
        if (pounceTicks < 0) return;
        LivingEntity target = stalker.getTarget();
        pounceTicks--;
        if (target != null && stalker.distanceToSqr(target) <= 2.6D * 2.6D) {
            target.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 30, 3));
            stalker.doHurtTarget(target);
            pounceTicks = -1;
            return;
        }
        if (pounceTicks <= 0 || (stalker.onGround() && stalker.getDeltaMovement().y <= 0.0D
                && pounceTicks < 26)) {
            pounceTicks = -1;
        }
    }
}
