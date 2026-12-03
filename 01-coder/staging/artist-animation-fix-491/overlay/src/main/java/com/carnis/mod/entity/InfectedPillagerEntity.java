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

public final class InfectedPillagerEntity extends SecondWaveInfectedEntity {
    private static final long BIOMASS_VALUE = 5L;
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.infected_pillager.idle");
    private static final RawAnimation WALK = RawAnimation.begin().thenLoop("animation.infected_pillager.walk");
    private static final RawAnimation AIM_CHARGE = RawAnimation.begin().thenPlay("animation.infected_pillager.aim_charge");
    private static final RawAnimation SHOOT_RECOIL = RawAnimation.begin().thenPlay("animation.infected_pillager.shoot_recoil");
    private static final RawAnimation DEATH = RawAnimation.begin().thenPlay("animation.infected_pillager.death");
    public InfectedPillagerEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
    }

    @Override
    protected String baseModelId() { return "infected_pillager"; }

    @Override
    protected String modelId() { return "infected_pillager"; }

    @Override
    protected long biomassValue() { return BIOMASS_VALUE; }

    @Override
    protected RawAnimation idleAnim() { return IDLE; }

    @Override
    protected RawAnimation locomotionAnim() { return WALK; }

    @Override
    protected AnimationController<SecondWaveInfectedEntity> actionController() {
        return new AnimationController<SecondWaveInfectedEntity>(this, "action", 1, state -> {
            if (swinging) return state.setAndContinue(SHOOT_RECOIL);
            state.getController().forceAnimationReset();
            return PlayState.STOP;
        }).triggerableAnim("death", DEATH)
      .triggerableAnim("aim_charge", AIM_CHARGE)
      .triggerableAnim("shoot_recoil", SHOOT_RECOIL);
    }

    @Override
    public void registerGoals() {
        goalSelector.addGoal(1, new NeedleArbalestGoal(this));
        goalSelector.addGoal(3, new MeleeAttackGoal(this, 0.9D, false));
        registerBaseGoals();
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 26.0D)
                .add(Attributes.ATTACK_DAMAGE, 7.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.26D)
                .add(Attributes.FOLLOW_RANGE, 28.0D);
    }

}
