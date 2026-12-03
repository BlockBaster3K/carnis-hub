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

public final class InfectedSlimeBEntity extends InfectedSlimeBaseEntity {
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.infected_slime_b.idle");
    private static final RawAnimation HOP_MOVE = RawAnimation.begin().thenLoop("animation.infected_slime_b.hop_move");
    private static final RawAnimation CAUSTIC_SPEW = RawAnimation.begin().thenPlay("animation.infected_slime_b.caustic_spew");
    private static final RawAnimation RUPTURE_DEATH = RawAnimation.begin().thenPlay("animation.infected_slime_b.rupture_death");
    public InfectedSlimeBEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
    }

    @Override
    protected String baseModelId() { return "infected_slime"; }

    @Override
    protected String modelId() { return "infected_slime_b"; }

    @Override
    protected String deathTriggerName() { return "rupture_death"; }

    @Override
    protected RawAnimation idleAnim() { return IDLE; }

    @Override
    protected RawAnimation locomotionAnim() { return HOP_MOVE; }

    @Override
    protected AnimationController<SecondWaveInfectedEntity> actionController() {
        return new AnimationController<SecondWaveInfectedEntity>(this, "action", 1, state -> {
            if (swinging) return state.setAndContinue(CAUSTIC_SPEW);
            state.getController().forceAnimationReset();
            return PlayState.STOP;
        }).triggerableAnim("rupture_death", RUPTURE_DEATH)
      .triggerableAnim("caustic_spew", CAUSTIC_SPEW);
    }

    @Override
    public void registerGoals() {
        goalSelector.addGoal(1, new AcidLobGoal(this, 8.0D, 20.0D, "caustic_spew"));
        goalSelector.addGoal(3, new MeleeAttackGoal(this, 0.9D, false));
        registerBaseGoals();
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 12.0D)
                .add(Attributes.ATTACK_DAMAGE, 2.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.30D)
                .add(Attributes.FOLLOW_RANGE, 16.0D);
    }
    @Override
    protected long biomassValue() { return 2L * getSlimeSize(); }

    /** «Мобильная мина»: при смерти взрывается 3–5 кислотными сгустками. */
    @Override
    public void die(net.minecraft.world.damagesource.DamageSource source) {
        super.die(source);
        if (level().isClientSide || !(level() instanceof net.minecraft.server.level.ServerLevel server)) return;
        int blobs = 3 + getRandom().nextInt(3);
        for (int i = 0; i < blobs; i++) {
            AcidLobProjectile blob = new AcidLobProjectile(server, this);
            double angle = getRandom().nextDouble() * Math.PI * 2.0D;
            double radius = 0.25D + getRandom().nextDouble() * 0.45D;
            blob.setPos(getX(), getY() + 0.5D, getZ());
            blob.setDeltaMovement(Math.cos(angle) * radius, 0.30D + getRandom().nextDouble() * 0.2D,
                    Math.sin(angle) * radius);
            server.addFreshEntity(blob);
        }
    }

}
