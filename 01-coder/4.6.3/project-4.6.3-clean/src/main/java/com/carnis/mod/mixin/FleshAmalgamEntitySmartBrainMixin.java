package com.carnis.mod.mixin;

import com.carnis.mod.entity.FleshAmalgamEntity;
import com.carnis.mod.entity.ai.HiveSwarmCoordinator;
import it.unimi.dsi.fastutil.objects.ObjectArrayList;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.Brain;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.schedule.Activity;
import net.tslat.smartbrainlib.api.SmartBrainOwner;
import net.tslat.smartbrainlib.api.core.BrainActivityGroup;
import net.tslat.smartbrainlib.api.core.SmartBrainProvider;
import net.tslat.smartbrainlib.api.core.behaviour.FirstApplicableBehaviour;
import net.tslat.smartbrainlib.api.core.behaviour.OneRandomBehaviour;
import net.tslat.smartbrainlib.api.core.behaviour.custom.attack.AnimatableMeleeAttack;
import net.tslat.smartbrainlib.api.core.behaviour.custom.look.LookAtTarget;
import net.tslat.smartbrainlib.api.core.behaviour.custom.misc.Idle;
import net.tslat.smartbrainlib.api.core.behaviour.custom.move.MoveToWalkTarget;
import net.tslat.smartbrainlib.api.core.behaviour.custom.path.SetRandomWalkTarget;
import net.tslat.smartbrainlib.api.core.behaviour.custom.path.SetWalkTargetToAttackTarget;
import net.tslat.smartbrainlib.api.core.behaviour.custom.target.InvalidateAttackTarget;
import net.tslat.smartbrainlib.api.core.behaviour.custom.target.SetPlayerLookTarget;
import net.tslat.smartbrainlib.api.core.behaviour.custom.target.SetRandomLookTarget;
import net.tslat.smartbrainlib.api.core.behaviour.custom.target.TargetOrRetaliate;
import net.tslat.smartbrainlib.api.core.sensor.ExtendedSensor;
import net.tslat.smartbrainlib.api.core.sensor.vanilla.NearbyLivingEntitySensor;
import net.tslat.smartbrainlib.api.core.sensor.vanilla.NearbyPlayersSensor;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import java.util.List;

/**
 * SBL-пилот для Мясного амальгама (директива владельца 2026-11-28, задача C107 волны 58).
 *
 * Применяется только при загруженном SmartBrainLib (вето-плагин
 * {@code SmartBrainMixinPlugin}). Без SBL классы этого пакета не загружаются,
 * и существо ведёт себя как в 3.12.0: ванильные цели, ни одного класса SBL.
 *
 * Технически: на этапе компиляции FleshAmalgamEntity не реализует SmartBrainOwner
 * (интерфейс появляется в классе только после применения миксина в рантайме),
 * поэтому интерфейс и все generics-биндинги здесь — raw с unchecked-предупреждениями.
 * Стиранные сигнатуры совпадают с методами интерфейса.
 *
 * Что переносит пилот: выбор цели (игроки + существа, допустимые координатором
 * роя), преследование на скорости 1.15×, ближний бой с замахом (геckolib-анимация
 * триггерится через LivingEntity.swinging тем же полем, что и ванильный
 * MeleeAttackGoal), случайное блуждание, взгляд на цель.
 * Способности (FleshAmalgamAbilityGoal, FleshAmalgamChargeGoal) НЕ отключаются
 * при SBL — мозг их не покрывает; перенос способностей на Behavior —
 * следующая, отдельная задача. При SBL отключаются только дублирующие цели
 * (Меле/блуждание/взгляд/выбор цели).
 *
 * Ограничения пилота (честно): замер TPS в этой среде невозможен (нет живого
 * сервера); поведение проверено только на уровне компиляции и гейта приёмки.
 */
@SuppressWarnings({"rawtypes", "unchecked"})
@Mixin(FleshAmalgamEntity.class)
public abstract class FleshAmalgamEntitySmartBrainMixin implements SmartBrainOwner {

    @Override
    public List getSensors() {
        return ObjectArrayList.<ExtendedSensor<FleshAmalgamEntity>>of(
                new NearbyPlayersSensor<FleshAmalgamEntity>(),
                new NearbyLivingEntitySensor<FleshAmalgamEntity>()
                        .setPredicate((target, entity) -> HiveSwarmCoordinator.validTarget(entity, target)));
    }

    @Override
    public BrainActivityGroup getCoreTasks() {
        BrainActivityGroup group = new BrainActivityGroup(Activity.CORE).priority(0);
        group.behaviours(
                new LookAtTarget<FleshAmalgamEntity>()
                        .runFor(entity -> entity.getRandom().nextIntBetweenInclusive(40, 300)),
                new MoveToWalkTarget<FleshAmalgamEntity>());
        return group;
    }

    @Override
    public BrainActivityGroup getIdleTasks() {
        BrainActivityGroup group = new BrainActivityGroup(Activity.IDLE).priority(10);
        group.behaviours(
                new FirstApplicableBehaviour<FleshAmalgamEntity>(
                        new TargetOrRetaliate<FleshAmalgamEntity>()
                                .attackablePredicate(target -> HiveSwarmCoordinator.validTarget((FleshAmalgamEntity) (Object) this, target)),
                        new SetPlayerLookTarget<FleshAmalgamEntity>(),
                        new SetRandomLookTarget<FleshAmalgamEntity>()),
                new OneRandomBehaviour<FleshAmalgamEntity>(
                        new SetRandomWalkTarget<FleshAmalgamEntity>().speedModifier(1),
                        new Idle<FleshAmalgamEntity>().runFor(entity -> entity.getRandom().nextIntBetweenInclusive(30, 60))));
        return group;
    }

    @Override
    public BrainActivityGroup getFightTasks() {
        BrainActivityGroup group = new BrainActivityGroup(Activity.FIGHT).priority(10)
                .requireAndWipeMemoriesOnUse(MemoryModuleType.ATTACK_TARGET);
        group.behaviours(
                new InvalidateAttackTarget<FleshAmalgamEntity>(),
                new SetWalkTargetToAttackTarget<FleshAmalgamEntity>()
                        .speedMod((owner, target) -> 1.15F),
                new AnimatableMeleeAttack<FleshAmalgamEntity>(0));
        return group;
    }

    // Перехват создания мозга: SBL-провайдер вместо ванильного.
    // Метод добавляется в класс существа миксином и виртуально побеждает
    // реализацию LivingEntity (как метод подкласса).
    protected Brain.Provider<FleshAmalgamEntity> brainProvider() {
        return new SmartBrainProvider((FleshAmalgamEntity) (Object) this);
    }

    // Тик мозга в S-AI шаге: @Inject гарантирует корректный SRG-маппинг
    // customServerAiStep (m_8024_) в production-сборке.
    @Inject(method = "customServerAiStep", at = @At("TAIL"))
    private void carnis$tickSmartBrain(CallbackInfo ci) {
        FleshAmalgamEntity self = (FleshAmalgamEntity) (Object) this;
        if (self.level() instanceof ServerLevel level) {
            ((Brain<FleshAmalgamEntity>) self.getBrain()).tick(level, self);
        }
    }
}
