package com.carnis.mod.block.entity;

import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.capability.infection.PlayerInfectionApi;
import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.init.ModBlockEntities;
import com.carnis.mod.init.ModSounds;
import com.carnis.mod.item.NeuroResonatorHelmetItem;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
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
 * Всевидящее Око — улучшенное Око Разума: тот же принцип, масштаб другой.
 * Радиус из конфига (по умолчанию 48 — втрое больше Ока).
 * Баффы Улью и дебаффы игрокам-угрозам — по тем же тогглам, что и у Ока.
 */
public final class AllSeeingEyeBlockEntity extends BlockEntity implements GeoBlockEntity, com.carnis.mod.economy.EconomicEye {
    private com.carnis.mod.economy.HiveNodeIdentity economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.unboundBlock();
    @Override public boolean economicEyeRemoved() { return isRemoved(); }
    @Override public boolean economicIdentityValid() { return economicIdentity.isValid(); }
    @Override public java.util.UUID economicHiveId() { return economicIdentity.hive(); }
    @Override public java.util.UUID economicInstanceId() { return economicIdentity.instance(); }
    @Override public boolean bindEconomicIdentity(java.util.UUID hive, java.util.UUID instance) {
        if (!economicIdentity.bind(hive, instance)) return false;
        setChanged(); return true;
    }
    @Override protected void saveAdditional(net.minecraft.nbt.CompoundTag tag) { super.saveAdditional(tag); economicIdentity.write(tag); }
    @Override public void load(net.minecraft.nbt.CompoundTag tag) { super.load(tag); economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.readBlock(tag); }

    private static final RawAnimation IDLE_ANIMATION = RawAnimation.begin()
            .thenLoop("animation.all_seeing_eye.idle");
    private static final RawAnimation BLINK_ANIMATION = RawAnimation.begin()
            .thenPlay("animation.all_seeing_eye.blink");
    private static final int BLINK_TICKS = 10;
    private static final int BLINK_MIN_TICKS = 80;
    private static final int BLINK_MAX_TICKS = 300;
    private final AnimatableInstanceCache animationCache = GeckoLibUtil.createInstanceCache(this);
    private int blinkCooldown = 60;
    private int blinkTicksRemaining;
    private static final int THREAT_SCAN_INTERVAL_TICKS = 20;
    private static final int AURA_INTERVAL_TICKS = 40;
    private static final int AURA_EFFECT_DURATION_TICKS = 60;
    private static final int AURA_REFRESH_THRESHOLD_TICKS = 40;

    public static final int CALM_STATE = 0;
    public static final int WATCHING_STATE = 1;
    public static final int ALERT_STATE = 2;
    public static final int FULL_ALERT_STATE = 3;

    private int alertLevel;
    private long alertUntil;
    private int tickCounter;
    private int activeRelays;

    public AllSeeingEyeBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.ALL_SEEING_EYE.get(), pos, state);
    }

    public int alertLevel() { return alertLevel; }

    private double radiusSquared() {
        int radius = activeRelays >= 2 ? 48 : 24;
        return (double) radius * radius;
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, AllSeeingEyeBlockEntity eye) {
        if (!(level instanceof ServerLevel server)) return;
        int previousRelays = eye.activeRelays;
        eye.activeRelays = com.carnis.mod.world.EyeRelayNetwork.get(server).tickEye(server, pos, true);
        if (eye.activeRelays != previousRelays) {
            eye.alertLevel = CALM_STATE; eye.alertUntil = 0; eye.tickCounter = THREAT_SCAN_INTERVAL_TICKS - 1;
        }
        if (eye.activeRelays == 0) return;
        com.carnis.mod.entity.ai.EyePatrol.scan(server, pos, true, eye.activeRelays >= 2 ? 48 : 24);
        eye.tickCounter++;
        if (eye.tickCounter % THREAT_SCAN_INTERVAL_TICKS == 0) eye.scanThreats(server, pos);
        // Загон добычи в желудочную купель (2026-11-29).
        if (eye.tickCounter % THREAT_SCAN_INTERVAL_TICKS == 0) {
            com.carnis.mod.world.GastricBasins.herdPsiSusceptible(server, pos, (eye.activeRelays >= 2 ? 48 : 24));
        }
        if (eye.tickCounter >= AURA_INTERVAL_TICKS) {
            eye.applyAura(server, pos);
            eye.tickCounter = 0;
        }
        if (eye.tickCounter % 10 == 0) {
            Vec3 center = Vec3.atCenterOf(pos);
            server.sendParticles(ParticleTypes.GLOW,
                    center.x, center.y + 0.35D, center.z,
                    4, 0.28D, 0.18D, 0.28D, 0.0D);
        }
    }

    private void scanThreats(ServerLevel server, BlockPos pos) {
        double radiusSq = radiusSquared();
        Player closest = null;
        double closestDist = Double.MAX_VALUE;
        AABB area = new AABB(pos).inflate(Math.sqrt(radiusSq) + 1.0D);
        for (Player player : server.getEntitiesOfClass(Player.class, area,
                p -> p.isAlive() && !p.isSpectator())) {
            double dist = player.distanceToSqr(pos.getX() + 0.5D, pos.getY() + 0.5D, pos.getZ() + 0.5D);
            if (dist > radiusSq || dist >= closestDist) continue;
            if (PlayerInfectionApi.isAssimilated(player) || NeuralMossBlock.isHive(player)) continue;
            closestDist = dist;
            closest = player;
        }
        if (closest != null) {
            int previous = this.alertLevel;
            int next = closestDist <= radiusSq / 9.0D ? FULL_ALERT_STATE
                    : closestDist <= radiusSq / 2.25D ? ALERT_STATE
                    : WATCHING_STATE;
            if (previous < ALERT_STATE && next >= ALERT_STATE) {
                server.playSound(null, pos, ModSounds.HIVE_ALARM.get(), SoundSource.BLOCKS, 0.9F, 1.15F);
            }
            this.alertLevel = next;
            com.carnis.mod.entity.ai.HiveSwarmCoordinator.eyeAlarm(server, pos, closest, activeRelays >= 2 ? 48.0D : 24.0D);
            this.alertUntil = server.getGameTime() + 100;
        } else if (server.getGameTime() >= this.alertUntil) {
            this.alertLevel = CALM_STATE;
        }
        setChanged();
    }

    private void applyAura(ServerLevel level, BlockPos pos) {
        if (this.alertLevel == CALM_STATE) return;
        boolean buffsEnabled = CarnisConfig.SERVER.hiveEyeBuffsEnabled.get();
        boolean debuffsEnabled = CarnisConfig.SERVER.hiveEyeDebuffsEnabled.get();
        if (!buffsEnabled && !debuffsEnabled) return;
        int radius = activeRelays >= 2 ? 48 : 24;
        double radiusSquared = (double) radius * radius;
        Vec3 center = Vec3.atCenterOf(pos);
        AABB area = AABB.ofSize(center, radius * 2.0D, radius * 2.0D, radius * 2.0D);
        for (LivingEntity entity : level.getEntitiesOfClass(LivingEntity.class, area,
                candidate -> candidate.isAlive() && !candidate.isSpectator())) {
            if (entity.position().distanceToSqr(center) > radiusSquared) continue;
            if (buffsEnabled && NeuralMossBlock.isHive(entity)) {
                switch (this.alertLevel) {
                    case WATCHING_STATE -> maintainAuraEffect(entity, MobEffects.MOVEMENT_SPEED, 0);
                    case ALERT_STATE -> {
                        maintainAuraEffect(entity, MobEffects.MOVEMENT_SPEED, 0);
                        maintainAuraEffect(entity, MobEffects.DAMAGE_BOOST, 0);
                    }
                    case FULL_ALERT_STATE -> {
                        maintainAuraEffect(entity, MobEffects.MOVEMENT_SPEED, 1);
                        maintainAuraEffect(entity, MobEffects.DAMAGE_BOOST, 1);
                        maintainAuraEffect(entity, MobEffects.DAMAGE_RESISTANCE, 0);
                    }
                    default -> {
                    }
                }
            } else if (debuffsEnabled && entity instanceof Player player
                    && !NeuralMossBlock.isHive(player)
                    && !PlayerInfectionApi.isAssimilated(player)
                    && !NeuroResonatorHelmetItem.isEquipped(player)) {
                if (this.alertLevel == ALERT_STATE) {
                    maintainAuraEffect(player, MobEffects.WEAKNESS, 0);
                } else if (this.alertLevel >= FULL_ALERT_STATE) {
                    maintainAuraEffect(player, MobEffects.WEAKNESS, 1);
                    maintainAuraEffect(player, MobEffects.MOVEMENT_SLOWDOWN, 1);
                }
            }
        }
    }

    /** Клиентский тик: самостоятельное моргание глаза (как у Ока Разума). */
    public static void clientTick(Level level, BlockPos pos, BlockState state, AllSeeingEyeBlockEntity eye) {
        if (eye.blinkCooldown > 0) eye.blinkCooldown--;
        if (eye.blinkTicksRemaining > 0) {
            eye.blinkTicksRemaining--;
            return;
        }
        if (eye.blinkCooldown <= 0) {
            eye.blinkTicksRemaining = BLINK_TICKS;
            eye.blinkCooldown = BLINK_MIN_TICKS + level.random.nextInt(BLINK_MAX_TICKS - BLINK_MIN_TICKS);
        }
    }

    public boolean isBlinking() {
        return blinkTicksRemaining > 0;
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() { return animationCache; }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "eye", 0,
                state -> state.setAndContinue(isBlinking() ? BLINK_ANIMATION : IDLE_ANIMATION)));
    }

    private static void maintainAuraEffect(LivingEntity entity, MobEffect effect, int amplifier) {
        MobEffectInstance existing = entity.getEffect(effect);
        if (existing != null && existing.getAmplifier() == amplifier
                && existing.getDuration() > AURA_REFRESH_THRESHOLD_TICKS) return;
        entity.addEffect(new MobEffectInstance(effect, AURA_EFFECT_DURATION_TICKS, amplifier));
    }
}
