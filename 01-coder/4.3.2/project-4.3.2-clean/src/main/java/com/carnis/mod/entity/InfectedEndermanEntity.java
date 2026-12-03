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

public final class InfectedEndermanEntity extends SecondWaveInfectedEntity {
    private static final long BIOMASS_VALUE = 6L;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.infected_enderman.idle");
    private static final RawAnimation STALK_WALK = RawAnimation.begin().thenLoop("animation.infected_enderman.stalk_walk");
    private static final RawAnimation CHASE_RUN = RawAnimation.begin().thenLoop("animation.infected_enderman.chase_run");
    private static final RawAnimation POUNCE_STRIKE = RawAnimation.begin().thenPlay("animation.infected_enderman.pounce_strike");
    private static final RawAnimation DEATH = RawAnimation.begin().thenPlay("animation.infected_enderman.death");
    public InfectedEndermanEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
    }

    @Override
    protected String baseModelId() { return "infected_enderman"; }

    @Override
    protected String modelId() { return "infected_enderman"; }

    @Override
    protected long biomassValue() { return BIOMASS_VALUE; }

    @Override
    protected RawAnimation idleAnim() { return IDLE; }

    @Override
    protected RawAnimation locomotionAnim() { return STALK_WALK; }
    @Override
    protected RawAnimation fastLocomotionAnim() { return CHASE_RUN; }

    @Override
    protected AnimationController<SecondWaveInfectedEntity> actionController() {
        return new AnimationController<SecondWaveInfectedEntity>(this, "action", 1, state -> {
            if (swinging) return state.setAndContinue(POUNCE_STRIKE);
            state.getController().forceAnimationReset();
            return PlayState.STOP;
        }).triggerableAnim("death", DEATH);
    }

    @Override
    public void registerGoals() {
        goalSelector.addGoal(1, new RiftTeleportGoal(this));
        goalSelector.addGoal(2, new RiftPounceGoal(this));
        goalSelector.addGoal(3, new MeleeAttackGoal(this, 1.3D, false));
        registerBaseGoals();
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 50.0D)
                .add(Attributes.ATTACK_DAMAGE, 10.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.32D)
                .add(Attributes.FOLLOW_RANGE, 16.0D)
                .add(Attributes.ARMOR, 4.0D);
    }

}
