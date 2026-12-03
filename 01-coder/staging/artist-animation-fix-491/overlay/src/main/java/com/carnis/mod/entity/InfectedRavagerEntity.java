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

public final class InfectedRavagerEntity extends SecondWaveInfectedEntity {
    private static final long BIOMASS_VALUE = 15L;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.infected_ravager.idle");
    private static final RawAnimation WALK = RawAnimation.begin().thenLoop("animation.infected_ravager.walk");
    private static final RawAnimation RAM_CHARGE = RawAnimation.begin().thenPlay("animation.infected_ravager.ram_charge");
    private static final RawAnimation GORE_BUCK = RawAnimation.begin().thenPlay("animation.infected_ravager.gore_buck");
    private static final RawAnimation DEATH = RawAnimation.begin().thenPlay("animation.infected_ravager.death");
    public InfectedRavagerEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
    }

    @Override
    protected String baseModelId() { return "infected_ravager"; }

    @Override
    protected String modelId() { return "infected_ravager"; }

    @Override
    protected long biomassValue() { return BIOMASS_VALUE; }

    @Override
    protected RawAnimation idleAnim() { return IDLE; }

    @Override
    protected RawAnimation locomotionAnim() { return WALK; }

    @Override
    protected AnimationController<SecondWaveInfectedEntity> actionController() {
        return new AnimationController<SecondWaveInfectedEntity>(this, "action", 1, state -> {
            if (swinging) return state.setAndContinue(GORE_BUCK);
            state.getController().forceAnimationReset();
            return PlayState.STOP;
        }).triggerableAnim("death", DEATH)
      .triggerableAnim("ram_charge", RAM_CHARGE)
      .triggerableAnim("gore_buck", GORE_BUCK);
    }

    @Override
    public void registerGoals() {
        goalSelector.addGoal(1, new SiegeRamGoal(this));
        goalSelector.addGoal(3, new MeleeAttackGoal(this, 1.1D, false));
        registerBaseGoals();
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 120.0D)
                .add(Attributes.ATTACK_DAMAGE, 14.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.22D)
                .add(Attributes.FOLLOW_RANGE, 24.0D)
                .add(Attributes.ARMOR, 10.0D)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1.0D);
    }

}
