package com.carnis.mod.entity.ai;

import com.carnis.mod.entity.FleshbornEntity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

/**
 * Прыжок Плоторождённого (fleshborn) на 4–8 блоков по цели с уроном
 * при приземлении вплотную. Заточен на добивание разбежавшихся целей:
 * срабатывает только с дистанции, от которой голый ближний бой не достанет.
 */
public final class FleshbornPounceGoal extends Goal {
    private static final double MIN_RANGE_SQUARED = 4.0D * 4.0D;
    private static final double MAX_RANGE_SQUARED = 8.0D * 8.0D;
    private static final double HORIZONTAL_IMPULSE = 0.95D;
    private static final double VERTICAL_IMPULSE = 0.42D;
    private static final double IMPACT_RANGE_SQUARED = 2.6D * 2.6D;
    private static final int COOLDOWN_TICKS = 80;
    private static final int MAX_FLIGHT_TICKS = 25;

    private final FleshbornEntity fleshborn;
    private int cooldown;
    private int flightTicks;
    private boolean launched;
    private boolean hitThisFlight;

    public FleshbornPounceGoal(FleshbornEntity fleshborn) {
        this.fleshborn = fleshborn;
        setFlags(EnumSet.of(Flag.MOVE, Flag.JUMP, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = fleshborn.getTarget();
        if (target == null || !target.isAlive() || cooldown > 0 || !fleshborn.onGround()) {
            return false;
        }
        double distance = fleshborn.distanceToSqr(target);
        return distance >= MIN_RANGE_SQUARED && distance <= MAX_RANGE_SQUARED;
    }

    @Override
    public boolean canContinueToUse() {
        return launched && flightTicks < MAX_FLIGHT_TICKS;
    }

    @Override
    public void start() {
        LivingEntity target = fleshborn.getTarget();
        if (target == null) return;
        Vec3 delta = target.position().subtract(fleshborn.position());
        Vec3 horizontal = new Vec3(delta.x, 0.0D, delta.z).normalize();
        fleshborn.setDeltaMovement(horizontal.scale(HORIZONTAL_IMPULSE).add(0.0D, VERTICAL_IMPULSE, 0.0D));
        fleshborn.hasImpulse = true;
        fleshborn.getNavigation().stop();
        launched = true;
        flightTicks = 0;
        hitThisFlight = false;
        fleshborn.triggerCombatAnimation("pounce");
    }

    @Override
    public void tick() {
        if (cooldown > 0) cooldown--;
        if (!launched) return;
        flightTicks++;
        Level level = fleshborn.level();
        LivingEntity target = fleshborn.getTarget();
        if (!hitThisFlight && target != null && target.isAlive()
                && fleshborn.distanceToSqr(target) <= IMPACT_RANGE_SQUARED) {
            hitThisFlight = true;
            // Урон прыжка = ATTACK_DAMAGE атрибута (как ближняя атака), без дополнительных эффектов.
            float damage = (float) fleshborn.getAttributeValue(
                    net.minecraft.world.entity.ai.attributes.Attributes.ATTACK_DAMAGE);
            target.hurt(level.damageSources().mobAttack(fleshborn), damage);
        }
        if (fleshborn.onGround() && flightTicks > 2) {
            launched = false;
        }
    }

    @Override
    public void stop() {
        cooldown = COOLDOWN_TICKS;
        launched = false;
        flightTicks = 0;
    }
}
