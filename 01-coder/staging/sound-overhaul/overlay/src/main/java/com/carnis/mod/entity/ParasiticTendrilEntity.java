package com.carnis.mod.entity;

import com.carnis.mod.event.IncubationEvents;
import com.carnis.mod.event.InfectionHandler;
import com.carnis.mod.init.ModParticles;
import com.carnis.mod.init.ModSounds;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.nbt.CompoundTag;
import javax.annotation.Nullable;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.MeleeAttackGoal;
import net.minecraft.world.entity.ai.goal.RandomStrollGoal;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.ai.goal.target.NearestAttackableTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

public final class ParasiticTendrilEntity extends Monster implements GeoEntity {
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.parasitic_tendril.idle");
    private static final int STEALTH_TICKS = 100;
    private static final int STEALTH_INTERVAL = 600;
    private static final EntityDataAccessor<Boolean> STEALTH =
            SynchedEntityData.defineId(ParasiticTendrilEntity.class, EntityDataSerializers.BOOLEAN);
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private long stealthUntil;
    private long nextStealthAt;

    @Override protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(STEALTH, false);
    }
    /** Server checks the clock directly; client reads the synchronized visual flag. */
    public boolean isStealthed() {
        return level().isClientSide ? entityData.get(STEALTH) : level().getGameTime() < stealthUntil;
    }
    private void tryStealth(LivingEntity prey) {
        if (!(level() instanceof ServerLevel server) || !isAlive() || prey == null || !prey.isAlive()
                || !isPrey(prey) || server.getGameTime() < nextStealthAt) return;
        long now = server.getGameTime();
        stealthUntil = now + STEALTH_TICKS;
        nextStealthAt = now + STEALTH_INTERVAL;
        entityData.set(STEALTH, true);
        com.carnis.mod.event.TendrilStealthEvents.clearNearbyTargets(server, this);
    }
    @Override public void setTarget(@Nullable LivingEntity target) {
        super.setTarget(target);
        if (getTarget() == target) tryStealth(target);
    }
    @Override public void tick() {
        if (level() instanceof ServerLevel server) {
            if (entityData.get(STEALTH) && server.getGameTime() >= stealthUntil) entityData.set(STEALTH, false);
            if (getTarget() != null) tryStealth(getTarget());
        }
        super.tick();
    }
    @Override public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putLong("CarnisStealthUntil", stealthUntil);
        tag.putLong("CarnisStealthReadyAt", nextStealthAt);
    }
    @Override public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        stealthUntil = Math.max(0L, tag.getLong("CarnisStealthUntil"));
        nextStealthAt = Math.max(0L, tag.getLong("CarnisStealthReadyAt"));
        if (!level().isClientSide) entityData.set(STEALTH, level().getGameTime() < stealthUntil);
    }
    public ParasiticTendrilEntity(EntityType<? extends Monster> type, Level level) { super(type, level); }
    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 10).add(Attributes.MOVEMENT_SPEED, .27)
                .add(Attributes.FOLLOW_RANGE, 24).add(Attributes.ATTACK_DAMAGE, 1);
    }
    @Override protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(2, new MeleeAttackGoal(this, 1.1D, false));
        goalSelector.addGoal(5, new RandomStrollGoal(this, .8D));
        targetSelector.addGoal(2, new HurtByTargetGoal(this));
        // N3: щупальце — своё для всех мобов улья. До этой правки фильтр
        // проверял только «можно ли заразить», а мобы улья формально проходят
        // isEligible (Monster в пространстве minecraft без владельца), поэтому
        // щупальце могло выбрать целью заражённого зомби или другого моба улья
        // и «заразить» своего же.
        //
        // 3.18.4: перевалидация цели на каждом тике охоти. NearestAttackableTargetGoal
        // проверяет предикат только при ВЫБОРЕ цели — моб, который инкубировал,
        // пока щупальце к нему добиралось, оставался целью навечно, и щупальце
        // «щёлкало» его до бесконечности (doHurtTarget отказывает молча).
        targetSelector.addGoal(1, new NearestAttackableTargetGoal<>(this, LivingEntity.class, 10, true, false,
                target -> isPrey(target)) {
            @Override public boolean canContinueToUse() {
                return super.canContinueToUse() && target != null && isPrey(target);
            }
        });
    }
    // Свой голос хурта и смерти: набор заражённого магмового куба. Sound 4.11.0-p2.
    @Override protected SoundEvent getHurtSound(DamageSource source) { return HiveVoices.TENDRIL.hurt(); }
    @Override protected SoundEvent getDeathSound() { return HiveVoices.TENDRIL.death(); }

    @Override public boolean doHurtTarget(Entity target) {
        if (!(level() instanceof ServerLevel server) || !(target instanceof LivingEntity host)
                || !host.isAlive() || !IncubationEvents.isEligible(host) || InfectionHandler.isInfected(host)) return false;
        boolean hostile = IncubationEvents.isHostileHost(host);
        boolean armored = false;
        for (EquipmentSlot slot : EquipmentSlot.values()) {
            if (slot.isArmor() && !host.getItemBySlot(slot).isEmpty()) { armored = true; break; }
        }
        // Armor subtracts 15 percentage points, not 15 percent of the chance.
        float chance = hostile ? (armored ? 0.30F : 0.45F) : 0.85F;
        boolean success = random.nextFloat() < chance;
        if (success) {
            InfectionHandler.begin(host);
            server.playSound(null, host.blockPosition(), SoundEvents.SLIME_SQUISH,
                    SoundSource.HOSTILE, 0.9F, 1.0F);
            server.sendParticles(ModParticles.BIOMASS_SPARK.get(), host.getX(), host.getY(0.6D), host.getZ(),
                    12, host.getBbWidth() * 0.3D, host.getBbHeight() * 0.2D, host.getBbWidth() * 0.3D, 0.03D);
        } else {
            host.hurt(server.damageSources().mobAttack(this), 1.0F);
            server.playSound(null, blockPosition(), ModSounds.ACID_SPLASH.get(), SoundSource.HOSTILE, 1.0F, 1.0F);
            server.sendParticles(ParticleTypes.POOF, getX(), getY(0.5D), getZ(), 12, .2D, .25D, .2D, .03D);
            server.sendParticles(ModParticles.BIOMASS_SPARK.get(), getX(), getY(0.5D), getZ(), 10, .2D, .25D, .2D, .08D);
        }
        discard();
        return true;
    }
    @Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "whip", 2, state -> state.setAndContinue(IDLE)));
    }
    /**
     * Кого щупальце имеет право атаковать.
     *
     * <p>Три условия, каждое закрывает свой класс ошибок:
     * <ol>
     *   <li>не своё ({@link #isHiveKin}) — мобы улья и уже заражённые;</li>
     *   <li>можно заразить ({@code IncubationEvents.isEligible}) — иначе удар
     *       не даёт эффекта и щупальце просто «щёлкает» по цели;</li>
     *   <li>ещё не инкубируют ({@code InfectionHandler.isInfected}) — повторное
     *       заражение того же носителя бессмысленно.</li>
     * </ol>
     *
     * <p>Мирные животные остаются добычей — это их роль в механике, и заказчик
     * подтвердил: сопротивления они не оказывают.
     */
    private static boolean isPrey(LivingEntity target) {
        if (isHiveKin(target)) return false;
        return IncubationEvents.isEligible(target) && !InfectionHandler.isInfected(target);
    }

    /** Своё для улья: любой моб этого мода и любой уже заражённый носитель. */
    private static boolean isHiveKin(LivingEntity target) {
        if (target instanceof HivemindLinkedMob) return true;
        if (InfectionHandler.isInfected(target)) return true;
        net.minecraft.resources.ResourceLocation id =
                net.minecraft.core.registries.BuiltInRegistries.ENTITY_TYPE.getKey(target.getType());
        return id != null && "carnis".equals(id.getNamespace());
    }

    @Override public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }
}
