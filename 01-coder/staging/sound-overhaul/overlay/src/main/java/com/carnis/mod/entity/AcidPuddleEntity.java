package com.carnis.mod.entity;

import com.carnis.mod.event.NeuroArmorEventHandler;
import com.carnis.mod.init.ModEffects;
import com.carnis.mod.init.ModSounds;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.AreaEffectCloud;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

/**
 * Кислотная лужа: 8 секунд, жжёт только не-ульянцев (яд VENOM при касании +
 * слабый магический урон каждые 10 тиков тем, кто стоит внутри).
 * Члены Улья и игроки в полном нейро-комплекте урона не получают.
 */
public final class AcidPuddleEntity extends AreaEffectCloud {
    /** Игроки, которых лужа уже обожгла: звук контакта — один раз на лужу и игрока. */
    private final Set<UUID> inside = new HashSet<>();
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
            // игрок вступил в лужу: всплеск под ногами, один раз на лужу и игрока
            if (living instanceof ServerPlayer player && inside.add(player.getUUID())) {
                server.playSound(null, player.getX(), player.getY(), player.getZ(),
                        ModSounds.ACID_SPLASH.get(), SoundSource.HOSTILE, 0.8F, 1.0F);
            }
            living.hurt(server.damageSources().magic(), 1.5F);
            living.addEffect(new net.minecraft.world.effect.MobEffectInstance(ModEffects.VENOM.get(), 60, 0));
        }
    }
}
