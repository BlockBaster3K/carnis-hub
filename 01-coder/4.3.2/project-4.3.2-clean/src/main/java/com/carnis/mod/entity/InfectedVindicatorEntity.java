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

public final class InfectedVindicatorEntity extends SecondWaveInfectedEntity {
    private static final long BIOMASS_VALUE = 7L;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.infected_vindicator.idle");
    private static final RawAnimation CHARGE_RUN = RawAnimation.begin().thenLoop("animation.infected_vindicator.charge_run");
    private static final RawAnimation OVERHEAD_CLEAVE = RawAnimation.begin().thenPlay("animation.infected_vindicator.overhead_cleave");
    private static final RawAnimation DEATH = RawAnimation.begin().thenPlay("animation.infected_vindicator.death");
    public InfectedVindicatorEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
    }

    @Override
    protected String baseModelId() { return "infected_vindicator"; }

    @Override
    protected String modelId() { return "infected_vindicator"; }

    @Override
    protected long biomassValue() { return BIOMASS_VALUE; }

    @Override
    protected RawAnimation idleAnim() { return IDLE; }

    @Override
    protected RawAnimation locomotionAnim() { return CHARGE_RUN; }

    @Override
    protected AnimationController<SecondWaveInfectedEntity> actionController() {
        return new AnimationController<SecondWaveInfectedEntity>(this, "action", 1, state -> {
            if (swinging) return state.setAndContinue(OVERHEAD_CLEAVE);
            state.getController().forceAnimationReset();
            return PlayState.STOP;
        }).triggerableAnim("death", DEATH)
      .triggerableAnim("overhead_cleave", OVERHEAD_CLEAVE);
    }

    @Override
    public void registerGoals() {
        goalSelector.addGoal(1, new HeavyCleaveGoal(this));
        goalSelector.addGoal(3, new MeleeAttackGoal(this, 1.0D, false));
        registerBaseGoals();
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 35.0D)
                .add(Attributes.ATTACK_DAMAGE, 12.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.25D)
                .add(Attributes.FOLLOW_RANGE, 16.0D)
                .add(Attributes.KNOCKBACK_RESISTANCE, 0.5D);
    }

}
