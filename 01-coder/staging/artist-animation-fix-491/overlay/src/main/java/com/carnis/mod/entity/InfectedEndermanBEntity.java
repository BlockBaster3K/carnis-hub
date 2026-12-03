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

public final class InfectedEndermanBEntity extends SecondWaveInfectedEntity {
    private static final long BIOMASS_VALUE = 5L;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.infected_enderman_b.idle");
    private static final RawAnimation WALK = RawAnimation.begin().thenLoop("animation.infected_enderman_b.walk");
    private static final RawAnimation TELEPORT_TWITCH = RawAnimation.begin().thenPlay("animation.infected_enderman_b.teleport_twitch");
    private static final RawAnimation ACOUSTIC_PULSE = RawAnimation.begin().thenPlay("animation.infected_enderman_b.acoustic_pulse");
    private static final RawAnimation DEATH = RawAnimation.begin().thenPlay("animation.infected_enderman_b.death");
    public InfectedEndermanBEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
    }

    @Override
    protected String baseModelId() { return "infected_enderman"; }

    @Override
    protected String modelId() { return "infected_enderman_b"; }

    @Override
    protected long biomassValue() { return BIOMASS_VALUE; }

    @Override
    protected RawAnimation idleAnim() { return IDLE; }

    @Override
    protected RawAnimation locomotionAnim() { return WALK; }

    @Override
    protected AnimationController<SecondWaveInfectedEntity> actionController() {
        return new AnimationController<SecondWaveInfectedEntity>(this, "action", 1, state -> {
            if (swinging) return state.setAndContinue(TELEPORT_TWITCH);
            state.getController().forceAnimationReset();
            return PlayState.STOP;
        }).triggerableAnim("death", DEATH)
      .triggerableAnim("teleport_twitch", TELEPORT_TWITCH)
      .triggerableAnim("acoustic_pulse", ACOUSTIC_PULSE);
    }

    @Override
    public void registerGoals() {
        goalSelector.addGoal(1, new SonicScreamGoal(this));
        goalSelector.addGoal(3, new MeleeAttackGoal(this, 1.0D, false));
        registerBaseGoals();
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 45.0D)
                .add(Attributes.ATTACK_DAMAGE, 6.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.28D)
                .add(Attributes.FOLLOW_RANGE, 16.0D);
    }

}
