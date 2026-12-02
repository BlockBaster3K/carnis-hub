package com.carnis.mod.entity;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.SpawnGroupData;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.control.MoveControl;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.util.Mth;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.DifficultyInstance;

import java.nio.charset.StandardCharsets;
import java.util.UUID;

/**
 * Базовая заготовка заражённого слизня (волна 2): размер 1/2/4 хранится в
 * синхронизированных данных, HP/урон/скорость масштабируются при спавне,
 * размеры распределяются взвешенно (45/35/20%). Локомоция — прыжковая
 * (SlimeBounceMoveControl по мотивам vanilla Slime.SlimeMoveControl).
 * Разделения на мелких при смерти НЕТ (по ТЗ волны 2).
 */
public abstract class InfectedSlimeBaseEntity extends SecondWaveInfectedEntity {
    protected static final EntityDataAccessor<Integer> SIZE =
            SynchedEntityData.defineId(InfectedSlimeBaseEntity.class, EntityDataSerializers.INT);
    private static final String SIZE_NBT = "carnis_slime_size";

    protected InfectedSlimeBaseEntity(net.minecraft.world.entity.EntityType<? extends Monster> type, Level level) {
        super(type, level);
        this.moveControl = new SlimeBounceMoveControl(this);
    }

    public int getSlimeSize() {
        return entityData.get(SIZE);
    }

    public void setSlimeSize(int size) {
        int clamped = size <= 1 ? 1 : (size <= 2 ? 2 : 4);
        entityData.set(SIZE, clamped);
        applySizeScaling(clamped);
        refreshDimensions();
    }

    @Override
    protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(SIZE, 1);
    }

    @Override
    public void onSyncedDataUpdated(EntityDataAccessor<?> key) {
        super.onSyncedDataUpdated(key);
        if (SIZE.equals(key)) {
            refreshDimensions();
        }
    }

    @Override
    public EntityDimensions getDimensions(Pose pose) {
        float edge = 0.52F * getSlimeSize();
        // fixed(...) — 100% стабильный API; eyeHeight фиксируется в 50% высоты.
        return EntityDimensions.fixed(edge, edge);
    }

    @Override
    public SpawnGroupData finalizeSpawn(ServerLevelAccessor level, DifficultyInstance difficulty,
                                        net.minecraft.world.entity.MobSpawnType spawnType,
                                        SpawnGroupData groupData, CompoundTag tag) {
        SpawnGroupData result = super.finalizeSpawn(level, difficulty, spawnType, groupData, tag);
        if (groupData == null || tag == null || !tag.contains(SIZE_NBT)) {
            RandomSource random = level.getRandom();
            float roll = random.nextFloat();
            int size = roll < 0.45F ? 1 : (roll < 0.80F ? 2 : 4);
            setSlimeSize(size);
        }
        setHealth(getMaxHealth());
        return result;
    }

    @Override
    public void readAdditionalSaveData(CompoundTag tag) {
        super.readAdditionalSaveData(tag);
        if (tag.contains(SIZE_NBT)) {
            setSlimeSize(tag.getInt(SIZE_NBT));
        } else {
            setSlimeSize(1);
        }
    }

    @Override
    public void addAdditionalSaveData(CompoundTag tag) {
        super.addAdditionalSaveData(tag);
        tag.putInt(SIZE_NBT, getSlimeSize());
    }

    private void applySizeScaling(int size) {
        String kind = getType().toString();
        AttributeInstance health = getAttribute(Attributes.MAX_HEALTH);
        AttributeInstance damage = getAttribute(Attributes.ATTACK_DAMAGE);
        AttributeInstance speed = getAttribute(Attributes.MOVEMENT_SPEED);
        if (health != null) {
            health.removeModifier(modifierId(kind, "health"));
            if (size == 2) health.addTransientModifier(new AttributeModifier(modifierId(kind, "health"),
                    "Carnis slime size", 1.0D, AttributeModifier.Operation.MULTIPLY_TOTAL));
            else if (size >= 4) health.addTransientModifier(new AttributeModifier(modifierId(kind, "health"),
                    "Carnis slime size", 3.0D, AttributeModifier.Operation.MULTIPLY_TOTAL));
        }
        if (damage != null) {
            damage.removeModifier(modifierId(kind, "damage"));
            if (size == 2) damage.addTransientModifier(new AttributeModifier(modifierId(kind, "damage"),
                    "Carnis slime size", 1.0D, AttributeModifier.Operation.MULTIPLY_TOTAL));
            else if (size >= 4) damage.addTransientModifier(new AttributeModifier(modifierId(kind, "damage"),
                    "Carnis slime size", 3.0D, AttributeModifier.Operation.MULTIPLY_TOTAL));
        }
        if (speed != null) {
            speed.removeModifier(modifierId(kind, "speed"));
            if (size == 2) speed.addTransientModifier(new AttributeModifier(modifierId(kind, "speed"),
                    "Carnis slime size", -0.0667D, AttributeModifier.Operation.MULTIPLY_TOTAL));
            else if (size >= 4) speed.addTransientModifier(new AttributeModifier(modifierId(kind, "speed"),
                    "Carnis slime size", -0.20D, AttributeModifier.Operation.MULTIPLY_TOTAL));
        }
        setHealth(Math.min(getHealth(), getMaxHealth()));
    }

    private static UUID modifierId(String kind, String attribute) {
        return UUID.nameUUIDFromBytes((kind + ":carnis_slime_size:" + attribute).getBytes(StandardCharsets.UTF_8));
    }

    @Override
    protected net.minecraft.world.entity.ai.goal.RandomStrollGoal wanderGoal() {
        return new net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal(this, 0.8D);
    }

    /** Прыжковая «ходьба»: как ванильный SlimeMoveControl, без копирования его багов. */
    private static final class SlimeBounceMoveControl extends MoveControl {
        private float targetYRot;
        private int jumpDelay = 5;

        private SlimeBounceMoveControl(Mob mob) {
            super(mob);
            this.targetYRot = mob.getYRot();
        }

        @Override
        public void setWantedPosition(double x, double y, double z, double speed) {
            double dx = x - this.mob.getX();
            double dz = z - this.mob.getZ();
            this.targetYRot = (float) Math.toDegrees(Math.atan2(dz, dx)) - 90.0F;
            this.speedModifier = speed;
            this.operation = MoveControl.Operation.MOVE_TO;
        }

        private static float rotlerpAngle(float current, float target, float maxDelta) {
            float delta = Mth.wrapDegrees(target - current);
            if (delta > maxDelta) delta = maxDelta;
            else if (delta < -maxDelta) delta = -maxDelta;
            return current + delta;
        }

        @Override
        public void tick() {
            this.mob.setYRot(rotlerpAngle(this.mob.getYRot(), this.targetYRot, 90.0F));
            this.mob.yBodyRot = this.mob.getYRot();
            this.mob.yHeadRot = this.mob.getYRot();
            if (this.operation == MoveControl.Operation.WAIT) {
                this.mob.setZza(0.0F);
                return;
            }
            if (this.operation == MoveControl.Operation.MOVE_TO) {
                this.operation = MoveControl.Operation.WAIT;
                float factor = (float) (this.speedModifier * this.mob.getAttributeValue(Attributes.MOVEMENT_SPEED));
                this.mob.setSpeed(factor);
                this.mob.setZza(1.0F);
                if (this.mob.onGround()) {
                    if (--this.jumpDelay <= 0) {
                        this.jumpDelay = this.mob.getRandom().nextInt(15) + 10;
                        this.mob.getJumpControl().jump();
                    }
                }
                return;
            }
            super.tick();
        }
    }
}
