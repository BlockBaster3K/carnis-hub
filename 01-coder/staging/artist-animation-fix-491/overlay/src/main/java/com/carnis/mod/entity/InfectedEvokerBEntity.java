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

public final class InfectedEvokerBEntity extends SecondWaveInfectedEntity {
    private static final long BIOMASS_VALUE = 6L;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.infected_evoker_b.idle");
    private static final RawAnimation WALK = RawAnimation.begin().thenLoop("animation.infected_evoker_b.walk");
    private static final RawAnimation PUPPET_CHANNEL = RawAnimation.begin().thenPlay("animation.infected_evoker_b.puppet_channel");
    private static final RawAnimation DEATH = RawAnimation.begin().thenPlay("animation.infected_evoker_b.death");
    public InfectedEvokerBEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
    }

    @Override
    protected String baseModelId() { return "infected_evoker"; }

    @Override
    protected String modelId() { return "infected_evoker_b"; }

    @Override
    protected long biomassValue() { return BIOMASS_VALUE; }

    @Override
    protected RawAnimation idleAnim() { return IDLE; }

    @Override
    protected RawAnimation locomotionAnim() { return WALK; }

    @Override
    protected AnimationController<SecondWaveInfectedEntity> actionController() {
        return new AnimationController<SecondWaveInfectedEntity>(this, "action", 1, state -> {
            if (swinging) return state.setAndContinue(PUPPET_CHANNEL);
            state.getController().forceAnimationReset();
            return PlayState.STOP;
        }).triggerableAnim("death", DEATH)
      .triggerableAnim("puppet_channel", PUPPET_CHANNEL);
    }

    @Override
    public void registerGoals() {
        goalSelector.addGoal(1, new KeepRangeGoal(this, 8.0D, 16.0D, 0.9D));
        goalSelector.addGoal(2, new HiveFrenzyAuraGoal(this));
        goalSelector.addGoal(3, new NeuralStunGoal(this));
        goalSelector.addGoal(4, new MeleeAttackGoal(this, 0.9D, false));
        registerBaseGoals();
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 30.0D)
                .add(Attributes.ATTACK_DAMAGE, 4.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.25D)
                .add(Attributes.FOLLOW_RANGE, 16.0D);
    }

}
