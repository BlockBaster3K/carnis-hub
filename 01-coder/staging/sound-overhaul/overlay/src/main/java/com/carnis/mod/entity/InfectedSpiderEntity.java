package com.carnis.mod.entity;

import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.monster.Spider;
import net.minecraft.world.level.Level;

public final class InfectedSpiderEntity extends Spider implements HivemindLinkedMob, AssimilatingMob, software.bernie.geckolib.animatable.GeoEntity {
    private static final net.minecraft.network.syncher.EntityDataAccessor<Integer> COMBAT_VARIANT =
            net.minecraft.network.syncher.SynchedEntityData.defineId(InfectedSpiderEntity.class,
                    net.minecraft.network.syncher.EntityDataSerializers.INT);
    private static final software.bernie.geckolib.core.animation.RawAnimation POUNCE =
            software.bernie.geckolib.core.animation.RawAnimation.begin().thenPlay("animation.infected_spider.pounce");
    private static final net.minecraft.network.syncher.EntityDataAccessor<Boolean> ASSIMILATING =
            net.minecraft.network.syncher.SynchedEntityData.defineId(InfectedSpiderEntity.class,
                    net.minecraft.network.syncher.EntityDataSerializers.BOOLEAN);

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(COMBAT_VARIANT, InfectedVariant.A.id());
        entityData.define(ASSIMILATING, false);
    }

    @Override
    public long getBiomassValue() { return 5L; }

    public InfectedVariant getCombatVariant() { return InfectedVariant.fromId(entityData.get(COMBAT_VARIANT)); }
    public boolean isVariantA() { return getCombatVariant() == InfectedVariant.A; }
    public void setCombatVariant(InfectedVariant variant) {
        entityData.set(COMBAT_VARIANT, variant.id());
        applyVariantAttributes(variant);
    }
    private void applyVariantAttributes(InfectedVariant variant) {
        VariantAttributes.apply(this, variant);
    }
    @Override
    public net.minecraft.world.entity.SpawnGroupData finalizeSpawn(
            net.minecraft.world.level.ServerLevelAccessor level, net.minecraft.world.DifficultyInstance difficulty,
            net.minecraft.world.entity.MobSpawnType spawnType, net.minecraft.world.entity.SpawnGroupData groupData,
            net.minecraft.nbt.CompoundTag tag) {
        net.minecraft.world.entity.SpawnGroupData result = super.finalizeSpawn(level, difficulty, spawnType, groupData, tag);
        // Выбор варианта здесь, а не в конструкторе: entityData доступен
        // только после defineSynchedData(), иначе значение откатывается к A.
        if (tag == null || !tag.contains(InfectedVariant.NBT_KEY, net.minecraft.nbt.Tag.TAG_INT)) {
            setCombatVariant(InfectedVariant.random(random));
        }
        applyVariantAttributes(getCombatVariant());
        setHealth(getMaxHealth());
        return result;
    }

    @Override
    public void addAdditionalSaveData(net.minecraft.nbt.CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt(InfectedVariant.NBT_KEY, getCombatVariant().id());
    }
    @Override
    public void readAdditionalSaveData(net.minecraft.nbt.CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.contains(InfectedVariant.NBT_KEY, net.minecraft.nbt.Tag.TAG_INT)) {
            setCombatVariant(InfectedVariant.fromId(tag.getInt(InfectedVariant.NBT_KEY)));
        } else {
            // /summon и прочие пути без NBT не проходят через finalizeSpawn,
            // поэтому вариант иначе навсегда остался бы A из defineSynchedData().
            setCombatVariant(InfectedVariant.random(random));
        }
    }

    @Override
    public boolean isAssimilating() { return entityData.get(ASSIMILATING); }

    @Override
    public void setAssimilating(boolean assimilating) { entityData.set(ASSIMILATING, assimilating); }

    /** Server-side GeckoLib trigger entry point for variant-A's pounce. */
    public void triggerCombatAnimation(String key) {
        if (!level().isClientSide) triggerAnim("action", key);
    }

    private final software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache geoCache =
            software.bernie.geckolib.util.GeckoLibUtil.createInstanceCache(this);

    @Override
    public void registerControllers(software.bernie.geckolib.core.animation.AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new software.bernie.geckolib.core.animation.AnimationController<>(this, "movement", 3,
                state -> {
                    if (isAssimilating()) return state.setAndContinue(software.bernie.geckolib.core.animation.RawAnimation.begin()
                            .thenLoop("animation.infected_spider.assimilate"));
                    if (state.isMoving()) {
                        state.getController().setAnimationSpeed(WalkAnimationSync.factor(this));
                        return state.setAndContinue(software.bernie.geckolib.core.animation.RawAnimation.begin()
                                .thenLoop("animation.infected_spider.walk"));
                    }
                    return state.setAndContinue(software.bernie.geckolib.core.animation.RawAnimation.begin()
                            .thenLoop("animation.infected_spider.idle"));
                }));
        controllers.add(new software.bernie.geckolib.core.animation.AnimationController<>(this, "action", 1, state -> {
            if (!isAssimilating() && swinging) return state.setAndContinue(software.bernie.geckolib.core.animation.RawAnimation.begin()
                    .thenPlay("animation.infected_spider.attack"));
            state.getController().forceAnimationReset();
            return software.bernie.geckolib.core.object.PlayState.STOP;
        }).triggerableAnim("pounce", POUNCE));
    }

    @Override
    public software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache getAnimatableInstanceCache() {
        return geoCache;
    }

    // Свой голос: набор заражённого пещерного паука вместо ванильного паука. Sound 4.11.0-p2.
    @Override
    protected net.minecraft.sounds.SoundEvent getAmbientSound() {
        return HiveVoices.INFECTED_SPIDER.ambient();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getHurtSound(net.minecraft.world.damagesource.DamageSource source) {
        return HiveVoices.INFECTED_SPIDER.hurt();
    }

    @Override
    protected net.minecraft.sounds.SoundEvent getDeathSound() {
        return HiveVoices.INFECTED_SPIDER.death();
    }

    public InfectedSpiderEntity(EntityType<? extends Spider> type, Level level) {
        super(type, level);
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new com.carnis.mod.entity.ai.HiveRelayDefenseGoal(this));
        super.registerGoals();
        goalSelector.addGoal(1, new com.carnis.mod.entity.ai.SpiderTankStompGoal(this));
        goalSelector.addGoal(2, new com.carnis.mod.entity.ai.SpiderCeilingAmbushGoal(this));
        goalSelector.addGoal(3, new com.carnis.mod.entity.ai.SpiderPounceGoal(this));
        moveRandomLookGoalToPriority(7);
        goalSelector.addGoal(8, new com.carnis.mod.entity.ai.CarnisFeedingGoal(this));
        goalSelector.addGoal(9, new com.carnis.mod.entity.ai.CarnisGestationGoal(this));
        goalSelector.addGoal(10, new com.carnis.mod.entity.ai.InfectedSpiderRangedSpatGoal(this));
        targetSelector.addGoal(4, new com.carnis.mod.entity.ai.CarnisHuntPreyGoal(this));
    }

    private void moveRandomLookGoalToPriority(int priority) {
        for (var wrappedGoal : goalSelector.getAvailableGoals()) {
            if (wrappedGoal.getGoal() instanceof net.minecraft.world.entity.ai.goal.RandomLookAroundGoal) {
                goalSelector.removeGoal(wrappedGoal.getGoal());
                goalSelector.addGoal(priority, new net.minecraft.world.entity.ai.goal.RandomLookAroundGoal(this));
                return;
            }
        }
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Spider.createAttributes().add(Attributes.MAX_HEALTH, 20.0D)
                .add(Attributes.ATTACK_DAMAGE, 3.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.22D);
    }
}
