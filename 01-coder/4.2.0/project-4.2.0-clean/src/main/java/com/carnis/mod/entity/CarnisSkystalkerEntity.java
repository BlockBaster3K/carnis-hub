package com.carnis.mod.entity;

import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.init.ModSounds;
import com.carnis.mod.world.HiveNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.FlyingMob;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

import javax.annotation.Nullable;
import java.util.EnumSet;
import java.util.List;

/**
 * Небокрыл Улья (Carnis Skystalker) — апофический летающий хищник (ТЗ 2026-11-30).
 * Ассеты Artist ред.2 (58 кубов, крыло посегментно), 128x128, циан-эмиссив.
 *
 * <p>Первый настоящий летун мода: {@code FlyingMob} ({@code HiveSentinelEntity}/
 * {@code CerebralNexusEntity} — стационарные турели с setNoGravity). Локомоция
 * написана с нуля: навигация/контроль наследуются у {@code FlyingPathNavigation}/
 * {@code FlyingMoveControl}; дискретных целей не хватает на облёт — поэтому цели
 * самописные ({@link CirclingGoal}, {@link RoostUnderCanopyGoal}, {@link DiveStrikeGoal}).
 *
 * <p>Рождение (решение Директора 2026-11-30): переваривание желудочной купели —
 * 10 % шанс, без популяционного лимита, только при фазе заражения ≥ 2
 * ({@code com.carnis.mod.world.SkystalkerBirths}).
 *
 * <p>ИИ: барражирование → выбор цели (игроки на элитрах в приоритете — «аэродром
 * Спорового Исполина») → пикирование → гарпунный хлыст в касание. Состояния AI
 * ↔ клипы GeckoLib: glide / dive / tail_harpoon_strike / death. Ключи дословные.
 */
public final class CarnisSkystalkerEntity extends FlyingMob implements GeoEntity, HivemindLinkedMob, BiomassValued {
    private static final RawAnimation GLIDE = RawAnimation.begin().thenLoop("animation.carnis_skystalker.fly_glide");
    private static final RawAnimation DIVE = RawAnimation.begin().thenLoop("animation.carnis_skystalker.fly_dive");
    private static final RawAnimation STRIKE = RawAnimation.begin().thenPlay("animation.carnis_skystalker.tail_harpoon_strike");
    private static final RawAnimation DEATH = RawAnimation.begin().thenPlayAndHold("animation.carnis_skystalker.death");

    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private boolean diving;
    private int strikeCooldown;

    public CarnisSkystalkerEntity(EntityType<? extends FlyingMob> type, Level level) {
        super(type, level);
        this.xpReward = 20;
    }

    @Override
    public long getBiomassValue() {
        return 40L; // предложение Интегратора; финальное число за Директором (баланс)
    }

    public boolean isDiving() {
        return diving;
    }

    public static AttributeSupplier.Builder createAttributes() {
        // Стартовые числа из handoff §7; MOVEMENT_SPEED не обнулён, баланс за Директором.
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 40.0D)
                .add(Attributes.ARMOR, 4.0D)
                .add(Attributes.ATTACK_DAMAGE, 7.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.3D)
                .add(Attributes.FLYING_SPEED, 0.6D)
                .add(Attributes.FOLLOW_RANGE, 48.0D);
    }

    @Override
    protected void registerGoals() {
        goalSelector.addGoal(0, new RoostUnderCanopyGoal());
        goalSelector.addGoal(1, new DiveStrikeGoal());
        goalSelector.addGoal(7, new CirclingGoal());
        targetSelector.addGoal(0, new NearestAttackableTargetGoal<>(this, Player.class, 0, true, false,
                target -> target instanceof Player player && player.isFallFlying()
                        && !player.isSpectator() && !player.isCreative()));
        targetSelector.addGoal(1, new NearestAttackableTargetGoal<>(this, LivingEntity.class, 8, true, false,
                target -> target != null && !NeuralMossBlock.isHive(target) && !target.isSpectator()
                        && !(target instanceof Player player && player.isCreative())));
    }

    @Override
    protected SoundEvent getAmbientSound() {
        return ModSounds.PHANTOM_WHISPER.get();
    }

    @Override
    protected SoundEvent getHurtSound(DamageSource source) {
        return ModSounds.HIVE_SPAWN_HURT.get();
    }

    @Override
    protected SoundEvent getDeathSound() {
        return ModSounds.HIVE_SPAWN_DEATH.get();
    }

    /**
     * Ответная ярость: {@code HurtByTargetGoal} требует {@code PathfinderMob}
     * (FlyingMob им не является), поэтому возмездие реализовано вручную —
     * кто ранил Небокрыла, тот и становится целью (если цели ещё нет).
     */
    @Override
    public boolean hurt(DamageSource source, float amount) {
        boolean wasHurt = super.hurt(source, amount);
        if (wasHurt && getTarget() == null) {
            LivingEntity attacker = getLastHurtByMob();
            if (attacker != null && attacker.isAlive() && !attacker.isSpectator()
                    && !(attacker instanceof net.minecraft.world.entity.player.Player player && player.isCreative())) {
                setTarget(attacker);
            }
        }
        return wasHurt;
    }

    @Override
    public void die(DamageSource source) {
        if (!level().isClientSide) triggerAnim("damage_controller", "death");
        super.die(source);
    }

    @Override
    protected void customServerAiStep() {
        super.customServerAiStep();
        if (strikeCooldown > 0) strikeCooldown--;
    }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(
                new AnimationController<>(this, "flight_controller", 5,
                        state -> state.setAndContinue(diving ? DIVE : GLIDE)),
                new AnimationController<>(this, "strike_controller", 2,
                        state -> PlayState.STOP).triggerableAnim("strike", STRIKE),
                new AnimationController<>(this, "damage_controller", 0,
                        state -> PlayState.STOP).triggerableAnim("death", DEATH)
        );
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() {
        return cache;
    }

    // ---------------------------------------------------------------
    // Цели
    // ---------------------------------------------------------------

    /** Общая облётная точка: только когда нет цели. */
    private final class CirclingGoal extends Goal {
        private long nextFlight;

        private CirclingGoal() {
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            return getTarget() == null && isAlive() && level().getGameTime() >= nextFlight;
        }

        @Override
        public void start() {
            nextFlight = level().getGameTime() + 60L + random.nextInt(60);
            double x = getX() + (random.nextDouble() - 0.5D) * 32.0D;
            double y = Math.max(level().getMinBuildHeight() + 4.0D,
                    Math.min(level().getMaxBuildHeight() - 2.0D, getY() + (random.nextDouble() - 0.5D) * 8.0D));
            double z = getZ() + (random.nextDouble() - 0.5D) * 32.0D;
            getNavigation().moveTo(x, y, z, 0.85D);
            diving = false;
        }
    }

    /** Парение под куполом ближайшего Спорового Исполина (известного индексу Улья). */
    private final class RoostUnderCanopyGoal extends Goal {
        private RoostUnderCanopyGoal() {
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Nullable
        private BlockPos canopy() {
            if (!(level() instanceof ServerLevel server)) return null;
            List<BlockPos> canopies = HiveNetwork.get(server).positions(HiveNetwork.Kind.SPORE_CANOPY, blockPosition(), 48);
            return canopies.isEmpty() ? null : canopies.get(0);
        }

        @Override
        public boolean canUse() {
            return getTarget() == null && isAlive() && canopy() != null;
        }

        @Override
        public boolean canContinueToUse() {
            return canUse();
        }

        @Override
        public void start() {
            BlockPos core = canopy();
            if (core == null) return;
            getNavigation().moveTo(core.getX() + 0.5D, core.getY() - 5.5D, core.getZ() + 0.5D, 0.7D);
            diving = false;
        }

        @Override
        public void tick() {
            BlockPos core = canopy();
            if (core == null) return;
            double dx = core.getX() + 0.5D - getX();
            double dz = core.getZ() + 0.5D - getZ();
            double d = dx * dx + dz * dz;
            if (d < 1.2D) {
                // Висим под куполом: гасим скорость, лёгкое покачивание.
                setDeltaMovement(getDeltaMovement().scale(0.55D));
                hasImpulse = true;
            } else if (d > 36.0D) {
                getNavigation().moveTo(core.getX() + 0.5D, core.getY() - 5.5D, core.getZ() + 0.5D, 0.7D);
            }
        }
    }

    /** Пикирование: сближение с заходом сверху, в касании — гарпунный хлыст. */
    private final class DiveStrikeGoal extends Goal {
        private DiveStrikeGoal() {
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        @Override
        public boolean canUse() {
            LivingEntity target = getTarget();
            return target != null && target.isAlive();
        }

        @Override
        public boolean canContinueToUse() {
            return canUse();
        }

        @Override
        public void start() {
            diving = true;
        }

        @Override
        public void stop() {
            diving = false;
        }

        @Override
        public void tick() {
            LivingEntity target = getTarget();
            if (target == null) return;
            getLookControl().setLookAt(target, 30.0F, 30.0F);
            double d = distanceTo(target);
            if (d > 2.1D) {
                diving = true;
                getNavigation().moveTo(target.getX(),
                        target.getY() + (d > 10.0D ? 2.5D : 0.6D), target.getZ(), 1.15D);
            } else {
                diving = false;
                getNavigation().stop();
                if (strikeCooldown <= 0 && level() instanceof ServerLevel server) {
                    strikeCooldown = 30;
                    if (target.hurt(server.damageSources().mobAttack(CarnisSkystalkerEntity.this),
                            (float) getAttributeValue(Attributes.ATTACK_DAMAGE))) {
                        target.setDeltaMovement(target.getDeltaMovement().add(0.0D, 0.45D, 0.0D));
                        target.hasImpulse = true;
                        triggerAnim("strike_controller", "strike");
                        server.playSound(null, blockPosition(), ModSounds.PHANTOM_WHISPER.get(),
                                SoundSource.HOSTILE, 0.9F, 1.6F);
                    }
                }
            }
        }
    }
}
