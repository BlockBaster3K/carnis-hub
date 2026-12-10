package com.carnis.mod.entity;

import com.carnis.mod.init.ModSounds;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.Arrow;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;

/**
 * Игла Разбойника-Лучезарного: без гравитации, пробивает одну цель,
 * дополнительный урон магией по попаданию (частичное «пробитие ~30% брони»,
 * как у снайперской стрелы; частичного игнорирования брони в 1.20.1 нет).
 */
public final class BoneNeedleProjectile extends Arrow {
    public BoneNeedleProjectile(EntityType<? extends BoneNeedleProjectile> type, Level level) {
        super(type, level);
        this.pickup = Pickup.DISALLOWED;
        setNoGravity(true);
    }

    public BoneNeedleProjectile(Level level, LivingEntity owner) {
        super(com.carnis.mod.init.ModEntities.BONE_NEEDLE.get(), level);
        this.pickup = Pickup.DISALLOWED;
        setNoGravity(true);
        setOwner(owner);
        setPierceLevel((byte) 1);
        setBaseDamage(6.0D);
    }

    @Override
    protected void onHitEntity(EntityHitResult hit) {
        super.onHitEntity(hit);
        if (!level().isClientSide && hit.getEntity() instanceof LivingEntity living && living.isAlive()) {
            living.hurt(level().damageSources().magic(), 2.5F);
        }
    }

    /** Звук попадания иглы (по цели и по блоку) — карнис-звук дротика вместо ванильной стрелы. */
    @Override
    protected SoundEvent getDefaultHitGroundSoundEvent() {
        return ModSounds.DART_HIT.get();
    }
}
