package com.carnis.mod.entity;

import com.carnis.mod.entity.ai.*;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.object.PlayState;

public final class InfectedVindicatorBEntity extends SecondWaveInfectedEntity {
    private static final long BIOMASS_VALUE = 5L;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.infected_vindicator_b.idle");
    private static final RawAnimation SPRINT = RawAnimation.begin().thenLoop("animation.infected_vindicator_b.sprint");
    private static final RawAnimation SCISSOR_FLURRY = RawAnimation.begin().thenPlay("animation.infected_vindicator_b.scissor_flurry");
    private static final RawAnimation DEATH = RawAnimation.begin().thenPlay("animation.infected_vindicator_b.death");
    public InfectedVindicatorBEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
    }

    @Override
    protected String baseModelId() { return "infected_vindicator"; }

    @Override
    protected String modelId() { return "infected_vindicator_b"; }

    @Override
    protected long biomassValue() { return BIOMASS_VALUE; }

    @Override
    protected RawAnimation idleAnim() { return IDLE; }

    @Override
    protected RawAnimation locomotionAnim() { return SPRINT; }

    @Override
    protected AnimationController<SecondWaveInfectedEntity> actionController() {
        return new AnimationController<SecondWaveInfectedEntity>(this, "action", 1, state -> {
            if (swinging) return state.setAndContinue(SCISSOR_FLURRY);
            state.getController().forceAnimationReset();
            return PlayState.STOP;
        }).triggerableAnim("death", DEATH)
      .triggerableAnim("scissor_flurry", SCISSOR_FLURRY);
    }

    @Override
    public void registerGoals() {
        goalSelector.addGoal(1, new FlurryLeapGoal(this));
        goalSelector.addGoal(3, new MeleeAttackGoal(this, 1.35D, false));
        registerBaseGoals();
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 28.0D)
                .add(Attributes.ATTACK_DAMAGE, 5.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.34D)
                .add(Attributes.FOLLOW_RANGE, 16.0D);
    }
    /** Двойной взмах: 50% кровотечения, 25% уязвимости (стёсывание брони). */
    @Override
    public boolean doHurtTarget(net.minecraft.world.entity.Entity target) {
        boolean success = super.doHurtTarget(target);
        if (success && !level().isClientSide && target instanceof net.minecraft.world.entity.LivingEntity victim) {
            if (getRandom().nextFloat() < 0.5F) {
                victim.addEffect(new net.minecraft.world.effect.MobEffectInstance(
                        com.carnis.mod.init.ModEffects.BLEEDING.get(), 100));
            }
            if (getRandom().nextFloat() < 0.25F) {
                victim.addEffect(new net.minecraft.world.effect.MobEffectInstance(
                        com.carnis.mod.init.ModEffects.VULNERABILITY.get(), 80));
            }
        }
        return success;
    }

}
