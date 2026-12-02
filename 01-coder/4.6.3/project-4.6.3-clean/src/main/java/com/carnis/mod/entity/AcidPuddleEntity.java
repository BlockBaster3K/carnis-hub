package com.carnis.mod.entity;

import com.carnis.mod.event.NeuroArmorEventHandler;
import com.carnis.mod.init.ModEffects;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.AreaEffectCloud;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;

/**
 * Кислотная лужа: 8 секунд, жжёт только не-ульянцев (яд VENOM при касании +
 * слабый магический урон каждые 10 тиков тем, кто стоит внутри).
 * Члены Улья и игроки в полном нейро-комплекте урона не получают.
 */
public final class AcidPuddleEntity extends AreaEffectCloud {
    public AcidPuddleEntity(EntityType<? extends AcidPuddleEntity> type, Level level) {
        super(type, level);
    }

    @Override
    public void tick() {
        super.tick();
        if (!(level() instanceof ServerLevel server) || isRemoved() || tickCount % 10 != 0) return;
        double radius = getRadius();
        for (LivingEntity living : server.getEntitiesOfClass(LivingEntity.class, getBoundingBox(),
                entity -> entity.isAlive()
                        && !(entity instanceof HivemindLinkedMob)
                        && !NeuroArmorEventHandler.isHiveEntity(entity)
                        && !(entity instanceof Player player && (player.isCreative() || player.isSpectator())))) {
            double dx = living.getX() - getX();
            double dz = living.getZ() - getZ();
            if (dx * dx + dz * dz > radius * radius) continue;
            living.hurt(server.damageSources().magic(), 1.5F);
            living.addEffect(new net.minecraft.world.effect.MobEffectInstance(ModEffects.VENOM.get(), 60, 0));
        }
    }
}
