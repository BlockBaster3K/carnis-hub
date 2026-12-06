package com.carnis.mod.entity;

import com.carnis.mod.init.ModEffects;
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

/**
 * Картечина споро-разбрызгивателя: летит почти по прямой (мизерная гравитация),
 * при попадании отравляет, при ударе о блок распускает короткое облако спор.
 */
public final class SporePelletEntity extends ThrowableItemProjectile {
    public SporePelletEntity(EntityType<? extends SporePelletEntity> type, Level level) {
        super(type, level);
    }

    public SporePelletEntity(Level level, LivingEntity owner) {
        super(ModEntities.SPORE_PELLET.get(), owner, level);
    }

    @Override
    protected Item getDefaultItem() {
        return ModItems.CARNIS_SPORE.get();
    }

    @Override
    protected float getGravity() {
        return 0.005F;
    }

    @Override
    public void tick() {
        super.tick();
        if (level().isClientSide && !isRemoved()) {
            level().addParticle(ParticleTypes.SPORE_BLOSSOM_AIR, getX(), getY(), getZ(), 0.0D, 0.01D, 0.0D);
        }
        if (!level().isClientSide && tickCount > 100) discard();
    }

    @Override
    protected boolean canHitEntity(Entity entity) {
        return super.canHitEntity(entity)
                && !com.carnis.mod.block.NeuralMossBlock.isHive(entity)
                && (!(entity instanceof net.minecraft.world.entity.player.Player player)
                || (!player.isCreative() && !player.isSpectator()));
    }

    @Override
    protected void onHitEntity(EntityHitResult hit) {
        super.onHitEntity(hit);
        if (level() instanceof ServerLevel server && hit.getEntity() instanceof LivingEntity living
                && living.isAlive() && !com.carnis.mod.block.NeuralMossBlock.isHive(living)
                && living.hurt(server.damageSources().thrown(this, getOwner()), 2.0F)) {
            living.addEffect(new net.minecraft.world.effect.MobEffectInstance(ModEffects.VENOM.get(), 60, 0));
        }
        if (!level().isClientSide) discard();
    }

    @Override
    protected void onHit(HitResult result) {
        super.onHit(result);
        if (!(level() instanceof ServerLevel server)) return;
        server.playSound(null, getX(), getY(), getZ(), ModSounds.SPORE_PUFF.get(), SoundSource.HOSTILE, 1.0F, 1.0F);
        if (result.getType() == HitResult.Type.BLOCK) {
            HiveSporeCloudEntity cloud = new HiveSporeCloudEntity(ModEntities.HIVE_SPORE_CLOUD.get(), server);
            if (getOwner() instanceof LivingEntity owner) cloud.setOwner(owner);
            cloud.setPos(getX(), getY(), getZ());
            cloud.setRadius(1.2F);
            cloud.setDuration(40);
            cloud.setWaitTime(0);
            cloud.setRadiusPerTick(0.0F);
            server.addFreshEntity(cloud);
        }
        discard();
    }

    @Override
    public Packet<ClientGamePacketListener> getAddEntityPacket() {
        return NetworkHooks.getEntitySpawningPacket(this);
    }
}
