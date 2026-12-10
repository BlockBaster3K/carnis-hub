package com.carnis.mod.entity;

import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.event.HypnosisEvents;
import com.carnis.mod.event.InfectionHandler;
import com.carnis.mod.world.HiveNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.animal.Cow;
import net.minecraft.world.entity.animal.Pig;
import net.minecraft.world.entity.animal.Sheep;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

public final class HiveSentinelEntity extends Monster implements GeoEntity, HivemindLinkedMob, BiomassValued {
    private static final RawAnimation IDLE_CLOSED = RawAnimation.begin().thenLoop("animation.hive_sentinel.idle_closed");
    private static final RawAnimation DEPLOY = RawAnimation.begin().thenPlay("animation.hive_sentinel.deploy");
    private static final RawAnimation SHOOT = RawAnimation.begin().thenPlay("animation.hive_sentinel.shoot");
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private boolean deployed;
    private BlockPos heartPos;
    private java.util.UUID originNexus;
    private long targetCacheUntil;
    private BlockPos targetCache;
    private static final int RETALIATION_COOLDOWN_TICKS = 60;
    private static final double RETALIATION_RANGE_SQUARED = 64.0D;
    private int retaliationCooldown;
    public HiveSentinelEntity(EntityType<? extends Monster> type, Level level) { super(type, level); setNoGravity(true); }
    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 60.0D)
                .add(Attributes.ARMOR, 8.0D).add(Attributes.KNOCKBACK_RESISTANCE, 1.0D).add(Attributes.MOVEMENT_SPEED, 0.0D);
    }
    @Override public long getBiomassValue() { return 40L; }
    public void setHeartPos(BlockPos pos) { heartPos = pos.immutable(); targetCacheUntil = 0L; }
    public BlockPos getHeartPos() { return heartPos; }
    public java.util.UUID getOriginNexus() { return originNexus; }
    public void setOriginNexus(java.util.UUID id) { originNexus = id; targetCacheUntil = 0L; }
    private void bindUnownedGuard(ServerLevel server) {
        if (heartPos != null) {
            if (!server.hasChunkAt(heartPos)) return;
            if (server.getBlockEntity(heartPos) instanceof PulsingHeartBlockEntity) return;
            heartPos = null; targetCache = null; targetCacheUntil = 0L;
            // After metamorphosis this guard remains linked to its original Nexus.
            if (originNexus != null) return;
        }
        BlockPos guardPos = blockPosition();
        var hearts = HiveNetwork.nearbyHearts(server, guardPos, 32);
        hearts.sort(java.util.Comparator.comparingDouble((PulsingHeartBlockEntity h) -> h.getBlockPos().distSqr(guardPos))
                .thenComparingLong(h -> h.getBlockPos().asLong()));
        for (PulsingHeartBlockEntity heart : hearts) if (heart.adoptUnboundSentinel(this)) return;
    }
    private boolean cachedTargetAvailable(ServerLevel server, BlockPos target) {
        if (!server.hasChunkAt(target) || server.isOutsideBuildHeight(target)) return false;
        var state = server.getBlockState(target);
        return state.is(com.carnis.mod.init.ModBlocks.STOMACH_POOL.get())
                || state.is(com.carnis.mod.init.ModBlocks.ABYSSAL_MAW.get())
                || com.carnis.mod.world.HiveCommand.usableBasin(server, target);
    }
    public BlockPos digestionTarget(ServerLevel server) {
        if (heartPos == null || !server.hasChunkAt(heartPos)
                || !(server.getBlockEntity(heartPos) instanceof PulsingHeartBlockEntity)) return null;
        if (server.getGameTime() < targetCacheUntil && (targetCache == null || cachedTargetAvailable(server, targetCache))) return targetCache;
        targetCacheUntil = server.getGameTime() + 20;
        targetCache = computeDigestionTarget(server);
        return targetCache;
    }
    /** Resolve only a usable organ belonging to this guard's heart or its originating Nexus. */
    public BlockPos signalDigestionTarget(ServerLevel server) {
        if (heartPos != null && server.hasChunkAt(heartPos)
                && server.getBlockEntity(heartPos) instanceof PulsingHeartBlockEntity) {
            BlockPos organ = digestionTarget(server);
            if (organ != null) return organ;
            // A large basin may operate even before a Nexus exists; a mini basin may not.
            BlockPos basin = com.carnis.mod.world.HiveCommand.preferredBasin(server, heartPos, 32);
            return basin != null && com.carnis.mod.world.HiveCommand.usableBasin(server, basin) ? basin : null;
        }
        if (originNexus == null || !(server.getEntity(originNexus) instanceof CerebralNexusEntity nexus)
                || !nexus.isAlive() || nexus.blockPosition().distSqr(blockPosition()) > 96D * 96D) return null;
        BlockPos basin = com.carnis.mod.world.HiveCommand.preferredBasin(server, nexus.blockPosition(), 96);
        if (basin != null) return basin;
        BlockPos maw = HiveNetwork.nearestLoaded(server, HiveNetwork.Kind.MAW, nexus.blockPosition(), 32);
        return maw != null ? maw : HiveNetwork.nearestLoaded(server, HiveNetwork.Kind.POOL, nexus.blockPosition(), 32);
    }
    private BlockPos computeDigestionTarget(ServerLevel server) {
        if (heartPos == null || !server.hasChunkAt(heartPos)) return null;
        if (!(server.getBlockEntity(heartPos) instanceof PulsingHeartBlockEntity heart)) return null;
        CerebralNexusEntity nexus = heart.controllingNexus(server);
        if (nexus != null && blockPosition().distSqr(nexus.blockPosition()) <= 96D * 96D) {
            BlockPos basin = com.carnis.mod.world.HiveCommand.preferredBasin(server, nexus.blockPosition(), 96);
            if (basin != null) return basin;
        }
        BlockPos maw = HiveNetwork.nearestLoaded(server, HiveNetwork.Kind.MAW, heartPos, 32);
        return maw != null ? maw : HiveNetwork.nearestLoaded(server, HiveNetwork.Kind.POOL, heartPos, 32);
    }
    @Override public boolean isPushable() { return false; }
    @Override public void push(double x, double y, double z) { }
    @Override protected void registerGoals() {
        // SBL-пилот: при загруженном SmartBrainLib выбор цели ведёт мозг
        // (target memory + mob.setTarget через TargetOrRetaliate), ванильная
        // цель только дублирует его. Без SBL — ровно поведение 3.12.0.
        if (com.carnis.mod.compat.sbl.SmartBrainIntegration.isActive(this)) return;
        targetSelector.addGoal(1, new HurtByTargetGoal(this));
    }
    @Override public void tick() {
        super.tick();
        setDeltaMovement(0, 0, 0);
        if (retaliationCooldown > 0) retaliationCooldown--;
        if (!(level() instanceof ServerLevel server) || !isAlive()) return;
        retaliate(server);
        if (Math.floorMod(server.getGameTime() + Math.floorMod(getUUID().hashCode(), 1200), 1200) == 0)
            com.carnis.mod.entity.ai.SentinelProvocation.pulse(server, this);
        if (tickCount % 20 != 0) return;
        bindUnownedGuard(server);
        if (tickCount % 100 == 0) server.playSound(null, blockPosition(), HiveVoices.SENTINEL.ambient(), SoundSource.HOSTILE, 1.0F, 1.0F);
        BlockPos target = digestionTarget(server);
        if (target == null) return;
        AABB area = getBoundingBox().inflate(16.0D);
        for (var mob : server.getEntitiesOfClass(net.minecraft.world.entity.Mob.class, area,
                a -> a.isAlive() && a.distanceToSqr(this) <= 256.0D
                        && com.carnis.mod.world.HiveCommand.isPeacefulPrey(a))) {
            if (com.carnis.mod.block.entity.StomachPoolBlockEntity.keepOrReleaseReservation(server, mob, target)) continue;
            HypnosisEvents.applySentinel(mob, server, this, target);
        }
    }
    private void retaliate(ServerLevel server) {
        if (retaliationCooldown > 0) return;
        LivingEntity target = getTarget();
        if (target == null || !target.isAlive() || distanceToSqr(target) > RETALIATION_RANGE_SQUARED) return;
        retaliationCooldown = RETALIATION_COOLDOWN_TICKS;
        if (!deployed) {
            deployed = true;
            triggerAnim("action", "deploy");
        } else {
            triggerAnim("action", "shoot");
        }
        if (target.hurt(server.damageSources().mobAttack(this), 1.0F)) {
            target.addEffect(new MobEffectInstance(MobEffects.CONFUSION, 60, 0));
        }
    }

    // Свой голос хурта и смерти: набор заражённого векса. Sound 4.11.0-p2.
    @Override protected SoundEvent getHurtSound(DamageSource source) { return HiveVoices.SENTINEL.hurt(); }
    @Override protected SoundEvent getDeathSound() { return HiveVoices.SENTINEL.death(); }

    @Override public void die(net.minecraft.world.damagesource.DamageSource source) {
        if (level() instanceof ServerLevel server) {
            com.carnis.mod.world.OrganRecoveryCooldown.destroyed(server,
                    com.carnis.mod.world.OrganRecoveryCooldown.Kind.SENTINEL, blockPosition(), heartPos, originNexus);
        }
        if (level() instanceof ServerLevel server && heartPos != null) {
            HiveNetwork.get(server).noteSentinelDeath(getUUID());
            if (server.hasChunkAt(heartPos) && server.getBlockEntity(heartPos) instanceof PulsingHeartBlockEntity heart)
                heart.sentinelDied(getUUID());
        }
        super.die(source);
    }
    @Override public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag); if (heartPos != null) tag.putLong("HiveHeart", heartPos.asLong());
        if (originNexus != null) tag.putUUID("OriginNexus", originNexus);
    }
    @Override public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag); if (tag.contains("HiveHeart")) heartPos = BlockPos.of(tag.getLong("HiveHeart"));
        originNexus = tag.hasUUID("OriginNexus") ? tag.getUUID("OriginNexus") : null;
    }
    @Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "idle", 0, state -> state.setAndContinue(IDLE_CLOSED)));
        controllers.add(new AnimationController<>(this, "action", 0, state -> PlayState.STOP)
                .triggerableAnim("deploy", DEPLOY)
                .triggerableAnim("shoot", SHOOT));
    }
    @Override public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }
}
