package com.carnis.mod.mixin;

import com.carnis.mod.entity.HiveSentinelEntity;
import it.unimi.dsi.fastutil.objects.ObjectArrayList;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.ai.Brain;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.schedule.Activity;
import net.tslat.smartbrainlib.api.SmartBrainOwner;
import net.tslat.smartbrainlib.api.core.BrainActivityGroup;
import net.tslat.smartbrainlib.api.core.SmartBrainProvider;
import net.tslat.smartbrainlib.api.core.behaviour.FirstApplicableBehaviour;
import net.tslat.smartbrainlib.api.core.behaviour.custom.look.LookAtAttackTarget;
import net.tslat.smartbrainlib.api.core.behaviour.custom.look.LookAtTarget;
import net.tslat.smartbrainlib.api.core.behaviour.custom.misc.Idle;
import net.tslat.smartbrainlib.api.core.behaviour.custom.target.InvalidateAttackTarget;
import net.tslat.smartbrainlib.api.core.behaviour.custom.target.SetPlayerLookTarget;
import net.tslat.smartbrainlib.api.core.behaviour.custom.target.TargetOrRetaliate;
import net.tslat.smartbrainlib.api.core.sensor.ExtendedSensor;
import net.tslat.smartbrainlib.api.core.sensor.vanilla.NearbyPlayersSensor;
import org.spongepowered.asm.mixin.Mixin;

import java.util.List;

/**
 * SBL-пилот для Стража улья (директива владельца 2026-11-28, задача C107 волны 58).
 *
 * Применяется только при загруженном SmartBrainLib (вето-плагин
 * {@code SmartBrainMixinPlugin}). Страж неподвижен (скорость 0, нет гравитации),
 * поэтому мозг переносит только выбор цели, взгляд и сброс мёртвой цели.
 * Реальное возмездие (урон и CONFUSION) остаётся в ручном retaliate() внутри
 * tick() существа и работает как в 3.12.0 — без двойного урона.
 *
 * Технически интерфейс и generics-биндинги raw: на этапе компиляции
 * HiveSentinelEntity не реализует SmartBrainOwner (интерфейс появляется
 * в классе только после применения миксина в рантайме). Стиранные сигнатуры
 * совпадают с методами интерфейса.
 *
 * Без SBL существо ведёт себя как в 3.12.0.
 */
@SuppressWarnings({"rawtypes", "unchecked"})
@Mixin(HiveSentinelEntity.class)
public abstract class HiveSentinelEntitySmartBrainMixin implements SmartBrainOwner {

    @Override
    public List getSensors() {
        return ObjectArrayList.<ExtendedSensor<HiveSentinelEntity>>of(
                new NearbyPlayersSensor<HiveSentinelEntity>());
    }

    @Override
    public BrainActivityGroup getCoreTasks() {
        BrainActivityGroup group = new BrainActivityGroup(Activity.CORE).priority(0);
        group.behaviours(
                new LookAtTarget<HiveSentinelEntity>()
                        .runFor(entity -> entity.getRandom().nextIntBetweenInclusive(40, 200)));
        return group;
    }

    @Override
    public BrainActivityGroup getIdleTasks() {
        BrainActivityGroup group = new BrainActivityGroup(Activity.IDLE).priority(10);
        group.behaviours(
                new FirstApplicableBehaviour<HiveSentinelEntity>(
                        new TargetOrRetaliate<HiveSentinelEntity>()
                                .attackablePredicate(target -> target instanceof net.minecraft.world.entity.player.Player player
                                        && player.isAlive() && !player.getAbilities().invulnerable),
                        new SetPlayerLookTarget<HiveSentinelEntity>()),
                new Idle<HiveSentinelEntity>()
                        .runFor(entity -> entity.getRandom().nextIntBetweenInclusive(20, 40)));
        return group;
    }

    @Override
    public BrainActivityGroup getFightTasks() {
        BrainActivityGroup group = new BrainActivityGroup(Activity.FIGHT).priority(10)
                .requireAndWipeMemoriesOnUse(MemoryModuleType.ATTACK_TARGET);
        group.behaviours(
                new InvalidateAttackTarget<HiveSentinelEntity>(),
                new LookAtAttackTarget<HiveSentinelEntity>());
        return group;
    }

    protected Brain.Provider<HiveSentinelEntity> brainProvider() {
        return new SmartBrainProvider((HiveSentinelEntity) (Object) this);
    }

    protected void customServerAiStep() {
        ServerLevel level = (ServerLevel) ((HiveSentinelEntity) (Object) this).level();
        ((Brain<HiveSentinelEntity>) ((HiveSentinelEntity) (Object) this).getBrain()).tick(level, (HiveSentinelEntity) (Object) this);
    }
}
