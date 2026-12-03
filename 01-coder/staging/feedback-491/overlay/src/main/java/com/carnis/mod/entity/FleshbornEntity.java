package com.carnis.mod.entity;

import com.carnis.mod.entity.ai.FleshbornPounceGoal;
import com.carnis.mod.entity.ai.HiveSwarmCoordinator;
import com.carnis.mod.init.ModSounds;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.LookAtPlayerGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.RandomLookAroundGoal;
import net.minecraft.world.entity.ai.goal.RandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Плоторождённый (fleshborn) — рядовая боевая единица Улья (ТЗ, 2026-11-29).
 *
 * <p>Обычный, многочисленный моб Улья: рождается из желудочной купели
 * тем же механизмом, что и Амальгама плоти, но несоизмеримо чаще
 * (см. {@code com.carnis.mod.world.FleshbornBirths}). Не гнушается никакой
 * территорией Улья, полностью невосприимчив к желудочному соку, мху
 * «нервный мох» и спорам — иммунитеты достаются статусом члена Улья
 * ({@link HiveEntity}/{@link HivemindLinkedMob}).
 *
 * <p>Боевое поведение: стая — при атаке поднимает тревогу среди сородичей
 * ({@link HurtByTargetGoal#setAlertOthers()}, ванилильный радиус тревоги
 * 16 блоков), на 4–8 блоках применяет Прыжок
 * ({@link FleshbornPounceGoal}), вплотную добивает ближним ударом
 * ({@code attack_slash}). От желудочного сока не бежит (в отличие от
 * непосвящённых), вместо этого Улья всё равно вперёд.
 *
 * <p>Замечание по ТЗ: ТЗ называло пакет {@code com.carnis.common.entity.hive};
 * вся кодовая база мода живёт в {@code com.carnis.mod.entity}, поэтому класс
 * размещён там же (расхождение зафиксировано в отчёте интегратора).
 */
public final class FleshbornEntity extends HiveEntity implements HivemindLinkedMob, GeoEntity {

    private static final long BIOMASS_VALUE = 3L;

    public static final double MAX_HEALTH = 28.0D;
    public static final double MOVEMENT_SPEED = 0.285D;
    public static final double ATTACK_DAMAGE = 6.0D;
    public static final double ARMOR = 4.0D;
    public static final double KNOCKBACK_RESISTANCE = 0.2D;
    public static final double FOLLOW_RANGE = 32.0D;

    private static final RawAnimation IDLE = RawAnimation.begin()
            .thenLoop("animation.carnis_fleshborn.idle");
    private static final RawAnimation WALK = RawAnimation.begin()
            .thenLoop("animation.carnis_fleshborn.walk");
    private static final RawAnimation RUN = RawAnimation.begin()
            .thenLoop("animation.carnis_fleshborn.run");
    private static final RawAnimation ATTACK_SLASH = RawAnimation.begin()
            .thenPlay("animation.carnis_fleshborn.attack_slash");
    private static final RawAnimation POUNCE = RawAnimation.begin()
            .thenPlay("animation.carnis_fleshborn.run");
    private static final RawAnimation DEATH = RawAnimation.begin()
            .thenPlay("animation.carnis_fleshborn.death");

    private final AnimatableInstanceCache geoCache = GeckoLibUtil.createInstanceCache(this);

    public FleshbornEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
        // ТЗ: maxUpStep = 1.0F — зашагивает на блок, как паук и странник в рядах Улья.
        setMaxUpStep(1.0F);
    }

    public void triggerCombatAnimation(String key) {
        if (!level().isClientSide) triggerAnim("action", key);
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "movement", 3, state -> {
            // Уступаем атакующему контроллеру: иначе RUN перебивает attack_slash
            // на общих костях и удар никогда не виден (заказчик 2026-11-30).
            if (this.swinging) return PlayState.STOP;
            if (state.isMoving()) {
                state.getController().setAnimationSpeed(WalkAnimationSync.factor(this));
                if (getDeltaMovement().horizontalDistanceSqr() > 0.09D) {
                    return state.setAndContinue(RUN);
                }
                return state.setAndContinue(WALK);
            }
            return state.setAndContinue(IDLE);
        }));
        controllers.add(new AnimationController<>(this, "action", 1, state -> {
            if (swinging) return state.setAndContinue(ATTACK_SLASH);
            state.getController().forceAnimationReset();
            return PlayState.STOP;
        }).triggerableAnim("pounce", POUNCE)
            .triggerableAnim("death", DEATH));
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return geoCache;
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(1, new FleshbornPounceGoal(this));
        goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.0D, true));
        goalSelector.addGoal(8, new RandomStrollGoal(this, 0.8D));
        goalSelector.addGoal(9, new LookAtPlayerGoal(this, Player.class, 10.0F));
        goalSelector.addGoal(10, new RandomLookAroundGoal(this));

        targetSelector.addGoal(1, new NearestAttackableTargetGoal<>(
                this, Player.class, true, target -> HiveSwarmCoordinator.validTarget(this, target)));
        targetSelector.addGoal(2, new HurtByTargetGoal(this).setAlertOthers());
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, MAX_HEALTH)
                .add(Attributes.MOVEMENT_SPEED, MOVEMENT_SPEED)
                .add(Attributes.ATTACK_DAMAGE, ATTACK_DAMAGE)
                .add(Attributes.ARMOR, ARMOR)
                .add(Attributes.KNOCKBACK_RESISTANCE, KNOCKBACK_RESISTANCE)
                .add(Attributes.FOLLOW_RANGE, FOLLOW_RANGE);
    }

    @Override
    public long getBiomassValue() {
        return BIOMASS_VALUE;
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.HIVE_SPAWN_IDLE.get();
    }

    @Override
    public boolean doHurtTarget(net.minecraft.world.entity.Entity target) {
        if (target instanceof LivingEntity livingTarget
                && !HiveSwarmCoordinator.validTarget(this, livingTarget)) return false;
        boolean success = super.doHurtTarget(target);
        if (success && !level().isClientSide) {
            level().playSound(null, blockPosition(), ModSounds.HIVE_SPAWN_ATTACK.get(),
                    SoundSource.HOSTILE, 1.0F, 1.1F);
        }
        return success;
    }

    @Override
    public void setTarget(LivingEntity target) {
        if (target != null && !HiveSwarmCoordinator.validTarget(this, target)) return;
        boolean wasUntargeted = getTarget() == null;
        super.setTarget(target);
        if (wasUntargeted && target != null && getTarget() == target && level() instanceof net.minecraft.server.level.ServerLevel server) {
            com.carnis.mod.entity.ai.HiveCombatSignal.alert(server, this, target, 1.1F);
        }
    }

    @Override
    public void die(DamageSource source) {
        if (!level().isClientSide) triggerCombatAnimation("death");
        super.die(source);
    }
}
