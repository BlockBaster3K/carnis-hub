package com.carnis.mod.block.entity;

import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.entity.HivemindLinkedMob;
import com.carnis.mod.init.ModBlockEntities;
import com.carnis.mod.init.ModParticles;
import com.carnis.mod.init.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import software.bernie.geckolib.animatable.GeoBlockEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Дозорная Игла — улучшенный Страж: безмолвный импульс на всю округу.
 * Раз в 5 секунд бьёт враждебных мобов в радиусе (конфиг, по умолчанию
 * 32 — в четыре раза больше, чем рейндж Стража) уроном, замедлением и
 * подсветкой. Своих не трогает.
 */
public final class SentinelBeaconBlockEntity extends BlockEntity implements GeoBlockEntity {
    private com.carnis.mod.economy.HiveNodeIdentity economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.unboundBlock();
    public boolean economicIdentityValid() { return economicIdentity.isValid(); }
    public java.util.UUID economicHiveId() { return economicIdentity.hive(); }
    public java.util.UUID economicInstanceId() { return economicIdentity.instance(); }
    public boolean bindEconomicIdentity(java.util.UUID hive, java.util.UUID instance) {
        if (!economicIdentity.bind(hive, instance)) return false;
        setChanged(); return true;
    }
    @Override protected void saveAdditional(net.minecraft.nbt.CompoundTag tag) { super.saveAdditional(tag); economicIdentity.write(tag); }
    @Override public void load(net.minecraft.nbt.CompoundTag tag) { super.load(tag); economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.readBlock(tag); }

    private static final RawAnimation IDLE_ANIMATION = RawAnimation.begin()
            .thenLoop("animation.watch_needle.idle");
    private final AnimatableInstanceCache animationCache = GeckoLibUtil.createInstanceCache(this);
    private static final int PULSE_INTERVAL_TICKS = 100;
    private long nextPulse;

    public SentinelBeaconBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.SENTINEL_SPIRE.get(), pos, state);
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() { return animationCache; }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "needle", 0,
                state -> state.setAndContinue(IDLE_ANIMATION)));
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, SentinelBeaconBlockEntity beacon) {
        if (!(level instanceof ServerLevel server)) return;
        long now = server.getGameTime();
        if (now < beacon.nextPulse) {
            if (now % 20 == 0) {
                server.sendParticles(ParticleTypes.ELECTRIC_SPARK,
                        pos.getX() + 0.5D, pos.getY() + 0.9D, pos.getZ() + 0.5D,
                        2, 0.15D, 0.1D, 0.15D, 0.02D);
            }
            return;
        }
        beacon.nextPulse = now + PULSE_INTERVAL_TICKS;
        if (!com.carnis.mod.block.HiveMultipart.spireFunctional(server,pos)) return;
        int radius = CarnisConfig.SERVER.sentinelSpireRadius.get();
        double damage = CarnisConfig.SERVER.sentinelSpireDamage.get();
        double radiusSquared = (double) radius * radius;
        Vec3 center = Vec3.atCenterOf(pos);
        AABB area = AABB.ofSize(center, radius * 2.0D, radius * 2.0D, radius * 2.0D);
        int struck = 0;
        for (Mob mob : server.getEntitiesOfClass(Mob.class, area,
                m -> m.isAlive() && !m.isRemoved()
                        && !NeuralMossBlock.isHive(m) && !(m instanceof HivemindLinkedMob))) {
            if (mob.position().distanceToSqr(center) > radiusSquared) continue;
            mob.hurt(server.damageSources().magic(), (float) damage);
            mob.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 100, 1));
            mob.addEffect(new MobEffectInstance(MobEffects.GLOWING, 200, 0));
            struck++;
        }
        double ringY = pos.getY() + 0.6D;
        for (int i = 0; i < 36; i++) {
            double angle = Math.PI * 2.0D * i / 36.0D;
            double dx = Math.cos(angle), dz = Math.sin(angle);
            server.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                    pos.getX() + 0.5D + dx * (radius * 0.6D), ringY, pos.getZ() + 0.5D + dz * (radius * 0.6D),
                    0, dx * 0.24D, 0.03D, dz * 0.24D, 1.0D);
        }
        server.playSound(null, pos, struck > 0 ? ModSounds.HIVE_ALARM.get() : ModSounds.HIVE_PULSE.get(),
                SoundSource.BLOCKS, 1.1F, 0.75F);
        beacon.setChanged();
    }
}
