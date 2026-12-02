package com.carnis.mod.entity.ai;

import com.carnis.mod.block.HiveBody;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/**
 * Проход мобов улья сквозь плоть: компенсация гравитации и сброс пути
 * (задача N4).
 *
 * <p>Сама проходимость сделана в {@link HiveBody} — коллизия клетки плоти
 * пуста для мобов namespace {@code carnis}. Здесь два следствия, без которых
 * она не работает.
 *
 * <p><b>1. Гравитация.</b> Когда коллизия клетки пуста, моб внутри плоти
 * падает: опоры под ним больше нет. Улей под землёй — значит моб проваливался
 * бы в пещеры и к бедроку. Пока моб внутри плоти, его вертикальная скорость не
 * накапливается вниз; как только он вышел — падает как все. Это не парение:
 * вверх моб не поднимается, а внутри улья «метра» падения просто нет.
 *
 * <p><b>2. Кэш пути.</b> {@code PathNavigation.createPath} возвращает прежний
 * путь, если цель не менялась (проверено по исходникам 1.20.1: условие
 * {@code path != null && !path.isDone() && set.contains(targetPos)}), — то есть
 * маршрут, построенный до входа в плоскость, моб не пересчитал бы. Поэтому при
 * смене «в плоти / не в плоти» вызывается {@code navigation.stop()}: следующий
 * поиск идёт с чистого листа.
 *
 * <p><b>Почему это не телепорт.</b> Заказчик оговорил отдельно. Моб идёт
 * обычным ходом: скорость, поворот, анимация — штатные, снимается только
 * столкновение с плотью и только у своих.
 */
public final class HivePhasing {
    /** Ключ в persistent data: был ли моб в плоти на прошлой проверке. */
    private static final String INSIDE_KEY = "carnis_hive_inside";
    /** Насколько часто пересчитывать (в тиках) — задаёт HivePhasingEvents. */
    public static final int TICK_INTERVAL = 4;

    private HivePhasing() {
    }

    /**
     * Пересчитать состояние моба. Вызывается раз в {@link #TICK_INTERVAL}
     * тиков из {@code HivePhasingEvents}.
     */
    public static void tick(Mob mob) {
        if (!(mob.level() instanceof ServerLevel level)) return;
        tickInternal(level, mob, true);
    }

    /**
     * Пересчитать состояние игрока в полном комплекте плотевой брони.
     *
     * <p>У игрока нет навигации по плоти, поэтому сбрасывать кэш маршрута не
     * требуется; компенсация гравитации — та же, что у мобов.
     */
    public static void tickPlayer(Player player) {
        if (!(player.level() instanceof ServerLevel level)) return;
        tickInternal(level, player, false);
    }

    private static void tickInternal(ServerLevel level, Entity entity, boolean canNavigate) {
        boolean inside = insideHive(level, entity);

        if (inside) {
            // Опоры под сущностью нет — не даём накопить падение.
            Vec3 motion = entity.getDeltaMovement();
            if (motion.y < 0.0D) {
                entity.setDeltaMovement(motion.x, 0.0D, motion.z);
            }
            entity.fallDistance = 0.0F;
        }

        // Смена режима — повод пересчитать маршрут: кэш мог быть построен до
        // того, как плоть стала проходимой, или наоборот — при выходе.
        boolean wasInside = entity.getPersistentData().getBoolean(INSIDE_KEY);
        if (wasInside != inside) {
            entity.getPersistentData().putBoolean(INSIDE_KEY, inside);
            if (canNavigate && entity instanceof Mob mob) mob.getNavigation().stop();
        }
        // 3.18.4: нисходящий маршрут СКВОЗЬ тело улья физически невозможен
        // (гравитация внутри плоти обнуляется): моб на крыше улья хочет
        // «провалиться» в клетку плоти и крутится на месте. Если цель
        // навигации — клетка тела улья НИЖЕ моба, путь не исполнится никогда;
        // снимаем его — моб честно выберет другую линию поведения.
        if (canNavigate && entity instanceof Mob mob) {
            var nav = mob.getNavigation();
            if (!nav.isDone()) {
                BlockPos targetPos = nav.getTargetPos();
                if (targetPos != null && targetPos.getY() < mob.blockPosition().getY()
                        && HiveBody.isHiveBody(level.getBlockState(targetPos))) {
                    nav.stop();
                }
            }
        }
    }

    /** Находится ли сущность в клетке плоти. */
    public static boolean insideHive(ServerLevel level, Entity entity) {
        return HiveBody.isHiveBody(level.getBlockState(entity.blockPosition()));
    }

    /**
     * Стоит ли моб вплотную к плоти — тогда у него есть повод искать вход.
     *
     * <p>Без этой проверки моб у стены не начнёт новый маршрут: старый уже
     * построен «в обход», а пересчёт запускается только по смене режима или по
     * новой цели.
     */
    public static boolean touchesHive(ServerLevel level, Mob mob) {
        BlockPos base = mob.blockPosition();
        if (HiveBody.isHiveBody(level.getBlockState(base))) return true;
        for (Direction direction : Direction.values()) {
            BlockPos next = base.relative(direction);
            if (!level.hasChunkAt(next)) continue;
            if (HiveBody.isHiveBody(level.getBlockState(next))) return true;
        }
        return false;
    }

    /** Для проверок урона: сущность сейчас в плоти и идёт сквозь неё. */
    public static boolean isPhasing(Mob mob) {
        return mob.level() instanceof ServerLevel level && insideHive(level, mob);
    }
}
