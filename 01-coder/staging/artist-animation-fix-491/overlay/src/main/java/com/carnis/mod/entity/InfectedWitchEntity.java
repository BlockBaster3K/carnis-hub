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

public final class InfectedWitchEntity extends SecondWaveInfectedEntity {
    private static final long BIOMASS_VALUE = 6L;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.infected_witch.idle");
    private static final RawAnimation WALK = RawAnimation.begin().thenLoop("animation.infected_witch.walk");
    private static final RawAnimation VENT_MIASMA = RawAnimation.begin().thenPlay("animation.infected_witch.vent_miasma");
    private static final RawAnimation STAFF_HEX = RawAnimation.begin().thenPlay("animation.infected_witch.staff_hex");
    private static final RawAnimation DEATH = RawAnimation.begin().thenPlay("animation.infected_witch.death");
    public InfectedWitchEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
    }

    @Override
    protected String baseModelId() { return "infected_witch"; }

    @Override
    protected String modelId() { return "infected_witch"; }

    @Override
    protected long biomassValue() { return BIOMASS_VALUE; }

    @Override
    protected RawAnimation idleAnim() { return IDLE; }

    @Override
    protected RawAnimation locomotionAnim() { return WALK; }

    @Override
    protected AnimationController<SecondWaveInfectedEntity> actionController() {
        return new AnimationController<SecondWaveInfectedEntity>(this, "action", 1, state -> {
            if (swinging) return state.setAndContinue(STAFF_HEX);
            state.getController().forceAnimationReset();
            return PlayState.STOP;
        }).triggerableAnim("death", DEATH)
      .triggerableAnim("vent_miasma", VENT_MIASMA)
      .triggerableAnim("staff_hex", STAFF_HEX);
    }

    @Override
    public void registerGoals() {
        goalSelector.addGoal(1, new MiasmaAuraGoal(this));
        goalSelector.addGoal(2, new VentMiasmaGoal(this));
        goalSelector.addGoal(3, new MeleeAttackGoal(this, 0.85D, false));
        registerBaseGoals();
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 32.0D)
                .add(Attributes.ATTACK_DAMAGE, 4.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.24D)
                .add(Attributes.FOLLOW_RANGE, 16.0D);
    }

}
