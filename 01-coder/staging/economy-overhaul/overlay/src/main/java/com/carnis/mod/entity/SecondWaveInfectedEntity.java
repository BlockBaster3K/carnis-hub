package com.carnis.mod.entity;

import com.carnis.mod.entity.ai.HiveDefendHeartGoal;
import com.carnis.mod.entity.ai.HiveEscortLeaderGoal;
import com.carnis.mod.entity.ai.HiveSwarmCoordinator;
import com.carnis.mod.init.ModSounds;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.RandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Общий предок 14 сущностей «Второй волны».
 * <p>
 * Объединяет то, что потеряно 2026-11-29 и восстанавливается: атрибуты задаются
 * статическими билдерами в конкретных классах, здесь — общая обвязка GeckoLib
 * (контроллеры movement/action), звуки пары A/B через {@link Wave2Sounds},
 * атака в ближнем бою с проверкой валидности цели, общие цели и триггер
 * анимации смерти. A/B — раздельные EntityType (см. ModEntities), ключ
 * анимации везде полный: {@code animation.<model_id>.<key>}.
 */
public abstract class SecondWaveInfectedEntity extends HiveEntity implements HivemindLinkedMob, GeoEntity {
    private final software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache geoCache =
            GeckoLibUtil.createInstanceCache(this);

    protected SecondWaveInfectedEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
    }

    /** Базовый modelId без суффикса {@code _b}: звуковой сет и имя анимации берутся от пары. */
    protected abstract String baseModelId();

    /** Полный modelId этой сущности (с {@code _b} при необходимости) — ключ в animations/entity. */
    protected String modelId() {
        return baseModelId();
    }

    protected abstract long biomassValue();

    /** Клип в стойке (loop). */
    protected abstract RawAnimation idleAnim();

    /** Циклический клип локомоции (loop); если у модели его нет — вернуть {@link #idleAnim()}. */
    protected abstract RawAnimation locomotionAnim();

    /** Есть ли отдельный клип локомоции (иначе анимация не переключается при движении). */
    protected boolean hasLocomotion() {
        return locomotionAnim() != idleAnim();
    }

    /** Быстрый циклический клип (chase_run / sprint): играется при горизонтальной скорости > 0.26 б/тик; null — клипа нет. */
    protected RawAnimation fastLocomotionAnim() {
        return null;
    }

    /** Контроллер "action" с triggerable-цепочками; конкретный моб решает, что триггерится. */
    protected abstract AnimationController<SecondWaveInfectedEntity> actionController();

    /** Имя triggerable-клипа смерти в контроллере action (у слизня B — rupture_death). */
    protected String deathTriggerName() {
        return "death";
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "movement", 3, state -> {
            if (state.isMoving() && hasLocomotion()) {
                state.getController().setAnimationSpeed(WalkAnimationSync.factor(this));
                RawAnimation fast = fastLocomotionAnim();
                if (fast != null && getDeltaMovement().horizontalDistance() > 0.26D) {
                    return state.setAndContinue(fast);
                }
                return state.setAndContinue(locomotionAnim());
            }
            return state.setAndContinue(idleAnim());
        }));
        controllers.add(actionController());
    }

    @Override
    public software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache getAnimatableInstanceCache() {
        return geoCache;
    }

    /** Случайное блуждание (слизни перекрывают на прыжковую версию). */
    protected net.minecraft.world.entity.ai.goal.RandomStrollGoal wanderGoal() {
        return new RandomStrollGoal(this, 0.8D);
    }

    /** Общие цели игромеханики: защита сердца, случайные блуждания, взгляд, цели. Вызывается из registerGoals. */
    protected void registerBaseGoals() {
        goalSelector.addGoal(0, new com.carnis.mod.entity.ai.HiveRelayDefenseGoal(this));
        goalSelector.addGoal(0, new HiveDefendHeartGoal(this));
        goalSelector.addGoal(3, new com.carnis.mod.entity.ai.CarnisFeedingGoal(this));
        goalSelector.addGoal(3, new com.carnis.mod.entity.ai.CarnisGestationGoal(this));
        goalSelector.addGoal(4, wanderGoal());
        goalSelector.addGoal(5, new HiveEscortLeaderGoal(this));
        goalSelector.addGoal(6, new LookAtPlayerGoal(this, Player.class, 8.0F));
        goalSelector.addGoal(7, new RandomLookAroundGoal(this));
        targetSelector.addGoal(1, new NearestAttackableTargetGoal<>(this, Player.class, 20, true, false,
                target -> HiveSwarmCoordinator.validTarget(this, target)));
        targetSelector.addGoal(2, new HurtByTargetGoal(this));
        targetSelector.addGoal(3, new com.carnis.mod.entity.ai.CarnisHuntPreyGoal(this));
    }

    @Override
    public long getBiomassValue() {
        return biomassValue();
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return Wave2Sounds.of(baseModelId()).ambient().get();
    }
    /**
     * Публичный доступ к ambient-звуку пары A/B для AI-целей из пакета
     * {@code entity.ai} (у них нет доступа к protected-методам).
     */
    public SoundEvent screamSound() {
        return getAmbientSound();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return Wave2Sounds.of(baseModelId()).hurt().get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return Wave2Sounds.of(baseModelId()).death().get();
    }

    @Override
    public boolean doHurtTarget(Entity target) {
        if (!(target instanceof LivingEntity livingTarget)
                || !HiveSwarmCoordinator.validTarget(this, livingTarget)) return false;
        boolean success = super.doHurtTarget(target);
        if (success && !level().isClientSide) {
            level().playSound(null, blockPosition(), Wave2Sounds.of(baseModelId()).attack().get(),
                    SoundSource.HOSTILE, 1.0F, 1.0F);
        }
        return success;
    }

    @Override
    public void setTarget(LivingEntity target) {
        if (target != null && !HiveSwarmCoordinator.validTarget(this, target)) return;
        boolean wasUntargeted = getTarget() == null;
        super.setTarget(target);
        if (wasUntargeted && target != null && getTarget() == target && level() instanceof net.minecraft.server.level.ServerLevel server) {
            com.carnis.mod.entity.ai.HiveCombatSignal.alert(server, this, target, 1.0F);
        }
    }

    @Override
    public void die(DamageSource source) {
        if (!level().isClientSide) {
            triggerAnim("action", deathTriggerName());
        }
        super.die(source);
    }
}
