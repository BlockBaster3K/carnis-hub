package com.carnis.mod.entity.ai;

import com.carnis.mod.entity.HiveSporeCloudEntity;
import com.carnis.mod.init.ModEntities;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.ai.goal.Goal;


/**
 * Miasma Incubator: почти постоянно держит вокруг себя облако миазмов
 * (радиус 4): повторно подкидывает облако спор при необходимости.
 * Урон/дот — входная механика HiveSporeCloudEntity (яд + заражение).
 */
public final class MiasmaAuraGoal extends Goal {
    private final net.minecraft.world.entity.Mob holder;

    public MiasmaAuraGoal(net.minecraft.world.entity.Mob holder) {
        this.holder = holder;
        setFlags(java.util.EnumSet.noneOf(Goal.Flag.class));
    }

    @Override
    public boolean canUse() {
        return holder.isAlive() && !holder.level().isClientSide;
    }

    @Override
    public boolean canContinueToUse() {
        return canUse();
    }

    @Override
    public void tick() {
        if (holder.tickCount % 20 != 0) return;
        if (!(holder.level() instanceof ServerLevel server)) return;
        boolean covered = server.getEntitiesOfClass(HiveSporeCloudEntity.class,
                holder.getBoundingBox().inflate(3.0D), cloud -> cloud.isAlive())
                .stream().anyMatch(cloud -> cloud.distanceToSqr(holder) < 9.0D);
        if (covered) return;
        HiveSporeCloudEntity cloud = new HiveSporeCloudEntity(ModEntities.HIVE_SPORE_CLOUD.get(), server);
        cloud.setOwner(holder);
        cloud.setSilent(true); // аура постоянная: звук контакта не нужен
        cloud.setPos(holder.getX(), holder.getY(), holder.getZ());
        cloud.setRadius(4.0F);
        cloud.setDuration(40);
        cloud.setWaitTime(0);
        cloud.setRadiusPerTick(0.0F);
        server.addFreshEntity(cloud);
    }
}
