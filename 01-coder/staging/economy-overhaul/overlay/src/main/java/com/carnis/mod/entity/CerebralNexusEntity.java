package com.carnis.mod.entity;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.target.HurtByTargetGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

/** Tier-two command node; later tier mechanics are intentionally not defined here. */
public final class CerebralNexusEntity extends Monster implements GeoEntity, HivemindLinkedMob, BiomassValued {
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    /** Якорь исходной позиции: Нексус — моб-«блок», он стоит на месте всю жизнь.
     * Взрыв отбрасывает его как обычного моба, а обнуление скорости на следующем
     * тике оставляло его висеть в воздухе (владелец 2026-11-30, пункт 2).
     * Якорь восстанавливается при отклонении; выживает сквозь перезагрузку чанка. */
    private Vec3 anchor;
    private long biomass;
    private com.carnis.mod.economy.HiveNodeIdentity economicIdentity;
    private static final int RETALIATION_COOLDOWN_TICKS = 40;
    private static final double RETALIATION_RANGE_SQUARED = 64.0D;
    private int retaliationCooldown;
    public CerebralNexusEntity(EntityType<? extends Monster> type, Level level) { super(type, level); setNoGravity(true); }
    public static AttributeSupplier.Builder createAttributes() {
        // Заказчик 2026-11-30: как железный голем (100 HP, броня 6) —
        // Нексус должен уничтожаться без особого труда.
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 100D).add(Attributes.ARMOR, 6D)
                .add(Attributes.KNOCKBACK_RESISTANCE, 1D).add(Attributes.MOVEMENT_SPEED, 0D);
    }
    @Override public long getBiomassValue() { return 100L; }
    public void setBiomass(long value) { biomass = Math.max(0L, value); }
    private com.carnis.mod.economy.HiveNodeIdentity economicIdentity() {
        if (economicIdentity == null) economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.unboundEntity(getUUID());
        return economicIdentity;
    }
    public java.util.UUID economicHiveId() { return economicIdentity().hive(); }
    public boolean economicIdentityValid() { return economicIdentity().isValid(); }
    public boolean bindEconomicHive(java.util.UUID hive) { return economicIdentity().bind(hive, getUUID()); }
    @Override public boolean isPushable() { return false; }
    @Override public void push(double x, double y, double z) { }
    /** Взрывы и прочее отбрасывание игнорируются: Нексус стоит на якоре (владелец 2026-11-30). */
    @Override public void knockback(double strength, double x, double z) { }
    @Override protected void registerGoals() {
        targetSelector.addGoal(1, new HurtByTargetGoal(this));
    }
    @Override public void tick() {
        super.tick();
        if (anchor == null) anchor = position();
        setDeltaMovement(0, 0, 0);
        if (!level().isClientSide && isAlive()) {
            Vec3 now = position();
            if (now.distanceToSqr(anchor) > 1.0e-4D) {
                setPos(anchor.x, anchor.y, anchor.z);
                setDeltaMovement(Vec3.ZERO);
                this.hurtMarked = true;
            }
        }
        if (retaliationCooldown > 0) retaliationCooldown--;
        if (level().isClientSide || !isAlive() || retaliationCooldown > 0) return;
        LivingEntity target = getTarget();
        if (target == null || !target.isAlive() || distanceToSqr(target) > RETALIATION_RANGE_SQUARED) return;
        retaliationCooldown = RETALIATION_COOLDOWN_TICKS;
        if (target.hurt(level().damageSources().mobAttack(this), 2.0F)) {
            target.knockback(0.25D, getX() - target.getX(), getZ() - target.getZ());
        }
    }
    @Override public void addAdditionalSaveData(CompoundTag tag) { super.addAdditionalSaveData(tag); tag.putLong("Biomass", biomass);
        economicIdentity().write(tag);
        if (anchor != null) { tag.putDouble("AnchorX", anchor.x); tag.putDouble("AnchorY", anchor.y); tag.putDouble("AnchorZ", anchor.z); } }
    @Override public void readAdditionalSaveData(CompoundTag tag) { super.readAdditionalSaveData(tag); biomass = Math.max(0, tag.getLong("Biomass"));
        economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.readEntity(tag, getUUID());
        if (tag.contains("AnchorX")) anchor = new Vec3(tag.getDouble("AnchorX"), tag.getDouble("AnchorY"), tag.getDouble("AnchorZ")); }
    @Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "idle", 0, state -> state.setAndContinue(RawAnimation.begin().thenLoop("animation.cerebral_nexus.idle"))));
    }
    @Override public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }
}
