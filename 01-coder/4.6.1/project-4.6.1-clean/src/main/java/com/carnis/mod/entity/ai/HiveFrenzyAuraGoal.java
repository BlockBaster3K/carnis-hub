package com.carnis.mod.entity.ai;

import com.carnis.mod.entity.HivemindLinkedMob;
import com.carnis.mod.init.ModEffects;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.Goal;

import java.util.EnumSet;
import java.util.List;

/**
 * Neural Puppeteer: аура +25% скорости/урона всем членам Улья в радиусе
 * 16 блоков (включая себя): эффект {@code carnis:frenzy_aura} (5 с,
 * обновляется раз в секунду, пока контроллер в бою). Без цели эффект не
 * подкидывается — вне боя аура затухает сама.
 */
public final class HiveFrenzyAuraGoal extends Goal {
    private static final int REFRESH_TICKS = 20;
    private static final int EFFECT_TICKS = 60;
    private static final double RADIUS = 16.0D;
    private final Mob puppeteer;

    public HiveFrenzyAuraGoal(Mob puppeteer) {
        this.puppeteer = puppeteer;
        setFlags(java.util.EnumSet.noneOf(Goal.Flag.class));
    }

    @Override
    public boolean canUse() {
        return puppeteer.isAlive() && !puppeteer.level().isClientSide
                && puppeteer.getTarget() != null;
    }

    @Override
    public boolean canContinueToUse() {
        return canUse();
    }

    @Override
    public void tick() {
        if (puppeteer.tickCount % REFRESH_TICKS != 0) return;
        if (!(puppeteer.level() instanceof ServerLevel server)) return;
        double radiusSqr = RADIUS * RADIUS;
        List<Mob> allies = server.getEntitiesOfClass(Mob.class,
                puppeteer.getBoundingBox().inflate(RADIUS),
                candidate -> candidate instanceof HivemindLinkedMob
                        && candidate.isAlive()
                        && candidate.distanceToSqr(puppeteer) <= radiusSqr);
        for (Mob ally : allies) {
            ally.addEffect(new MobEffectInstance(ModEffects.FRENZY_AURA.get(), EFFECT_TICKS, 0, false, false));
        }
    }
}
