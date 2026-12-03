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

public final class InfectedRavagerBEntity extends SecondWaveInfectedEntity {
    private static final long BIOMASS_VALUE = 12L;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.infected_ravager_b.idle");
    private static final RawAnimation WALK = RawAnimation.begin().thenLoop("animation.infected_ravager_b.walk");
    private static final RawAnimation SIEGE_BRACE = RawAnimation.begin().thenPlay("animation.infected_ravager_b.siege_brace");
    private static final RawAnimation VOLLEY_FIRE = RawAnimation.begin().thenPlay("animation.infected_ravager_b.volley_fire");
    private static final RawAnimation DEATH = RawAnimation.begin().thenPlay("animation.infected_ravager_b.death");
    public InfectedRavagerBEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
    }

    @Override
    protected String baseModelId() { return "infected_ravager"; }

    @Override
    protected String modelId() { return "infected_ravager_b"; }

    @Override
    protected long biomassValue() { return BIOMASS_VALUE; }

    @Override
    protected RawAnimation idleAnim() { return IDLE; }

    @Override
    protected RawAnimation locomotionAnim() { return WALK; }

    @Override
    protected AnimationController<SecondWaveInfectedEntity> actionController() {
        return new AnimationController<SecondWaveInfectedEntity>(this, "action", 1, state -> {
            if (swinging) return state.setAndContinue(VOLLEY_FIRE);
            state.getController().forceAnimationReset();
            return PlayState.STOP;
        }).triggerableAnim("death", DEATH)
      .triggerableAnim("siege_brace", SIEGE_BRACE)
      .triggerableAnim("volley_fire", VOLLEY_FIRE);
    }

    @Override
    public void registerGoals() {
        goalSelector.addGoal(1, new SiegeModeGoal(this));
        goalSelector.addGoal(2, new KeepRangeGoal(this, 15.0D, 24.0D, 0.8D));
        goalSelector.addGoal(3, new MeleeAttackGoal(this, 0.9D, false));
        registerBaseGoals();
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 100.0D)
                .add(Attributes.ATTACK_DAMAGE, 8.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.20D)
                .add(Attributes.FOLLOW_RANGE, 24.0D)
                .add(Attributes.ARMOR, 8.0D);
    }
    /** «Закопка»: пока цель дальше 15 блоков, входящий урон режется вдвое. */
    public boolean isDugIn() {
        net.minecraft.world.entity.LivingEntity target = getTarget();
        return target != null && target.isAlive() && distanceToSqr(target) > 15.0D * 15.0D;
    }

    @Override
    public boolean hurt(net.minecraft.world.damagesource.DamageSource source, float amount) {
        if (isDugIn()) amount *= 0.5F;
        return super.hurt(source, amount);
    }

}
