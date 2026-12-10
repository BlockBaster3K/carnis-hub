package com.carnis.mod.entity;

import com.carnis.mod.init.ModEntities;
import com.carnis.mod.init.ModItems;
import com.carnis.mod.init.ModSounds;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.ThrowableItemProjectile;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraftforge.network.NetworkHooks;

/** Навесной желчный заряд (Caustic Polyp / Caustic Spitter): по попаданию оставляет кислотную лужу на 8 с. */
public final class AcidLobProjectile extends ThrowableItemProjectile {
    public AcidLobProjectile(EntityType<? extends AcidLobProjectile> type, Level level) {
        super(type, level);
    }

    public AcidLobProjectile(Level level, LivingEntity owner) {
        super(ModEntities.ACID_LOB.get(), owner, level);
    }

    @Override
    protected Item getDefaultItem() {
        return ModItems.AMALGAM_BILE_GLOB.get();
    }

    @Override
    public void tick() {
        super.tick();
        if (level().isClientSide && !isRemoved()) {
            level().addParticle(ParticleTypes.ITEM_SLIME, getX(), getY(), getZ(), 0.0D, 0.01D, 0.0D);
        }
        if (!level().isClientSide && tickCount > 200) {
            burst();
        }
    }

    @Override
    protected void onHitEntity(EntityHitResult hit) {
        super.onHitEntity(hit);
        if (level() instanceof ServerLevel server && hit.getEntity() instanceof LivingEntity living
                && !com.carnis.mod.block.NeuralMossBlock.isHive(living)
                && living.hurt(server.damageSources().thrown(this, getOwner()), 3.0F)) {
            living.addEffect(new net.minecraft.world.effect.MobEffectInstance(
                    com.carnis.mod.init.ModEffects.VENOM.get(), 60, 0));
        }
        if (!level().isClientSide) {
            burst();
        }
    }

    @Override
    protected void onHit(HitResult result) {
        super.onHit(result);
        if (!level().isClientSide) {
            burst();
        }
    }

    private void burst() {
        if (!(level() instanceof ServerLevel server) || isRemoved()) return;
        AcidPuddleEntity puddle = new AcidPuddleEntity(ModEntities.ACID_PUDDLE.get(), server);
        if (getOwner() instanceof LivingEntity owner) puddle.setOwner(owner);
        puddle.setPos(getX(), getY(), getZ());
        puddle.setRadius(2.0F);
        puddle.setDuration(160);
        puddle.setWaitTime(0);
        puddle.setRadiusPerTick(0.0F);
        puddle.setParticle(ParticleTypes.ITEM_SLIME);
        server.addFreshEntity(puddle);
        server.playSound(null, getX(), getY(), getZ(), ModSounds.ACID_SPLASH.get(), SoundSource.HOSTILE, 1.0F, 1.0F);
        server.sendParticles(ParticleTypes.ITEM_SLIME, getX(), getY() + 0.1D, getZ(),
                12, 0.25D, 0.15D, 0.25D, 0.02D);
        discard();
    }

    @Override
    public Packet<ClientGamePacketListener> getAddEntityPacket() {
        return NetworkHooks.getEntitySpawningPacket(this);
    }
}
