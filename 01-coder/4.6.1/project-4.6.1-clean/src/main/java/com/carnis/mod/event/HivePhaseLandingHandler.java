package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.HiveBody;
import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Посадка на верхнюю поверхность тела улья (пакет 3.11.1).
 *
 * <p><b>Почему не коллизия.</b> Верхнюю поверхность плоти нельзя закрыть
 * ванильной коллизией: она общая на всех осях, и любой её слой режет и
 * горизонтальный проход, и стойку внутри массы. Пустая коллизия (пакеты
 * 3.7–3.10) этого не давала в обратную сторону: падающая сверху сущность
 * проваливалась внутрь улья. См. {@code HiveBody#collisionFor}.
 *
 * <p><b>Что делает обработчик.</b> Раз в тик, до передвижения, для каждой
 * «проходящей сквозь улей» сущности, движущейся вниз, ищется самая высокая
 * верхняя грань блока улья в пересечении с ходом этого тика — и сущность
 * ставится на неё: {@code motion.y = 0}, падение обнуляется,
 * {@code onGround = true}. Это и есть «не падать в блоки под собой» при
 * свободном горизонтальном проходе.
 *
 * <p>Два правила поиска грани (оба — в вертикальном пролёте
 * {@code [nextFeet, feet]}):
 * <ol>
 *   <li><b>пересечение</b> — грань лежит на уровне {@code feet} или ниже
 *       ({@code candidate <= feet}): сужение, порождаемое гравитацией этого
 *       тика; ловит падение с любой скорости и любой глубины куба;</li>
 *   <li><b>возврат сабмерсии</b> — {@code feet} уже внутри клетки
 *       ({@code candidate - feet} в пределах гравитационного дипа одного
 *       тика): возвращает на грань ровно дип-разницу, накопиться она не
 *       может.</li>
 * </ol>
 * Нижний запас — {@link #GRAVITY_MARGIN} сверх хода: грань, лежащую
 * непосредственно под предсказанной точкой приземления, тоже нужно поймать.
 *
 * <p>Внутри массы клеточный джиттер ограничен дипом одного тика (грань
 * возвращается обратно в этот же обработчик); мобам Carnis и игроку в полном
 * плотевом комплекте внутри массы гравитацию компенсирует {@code HivePhasing}.
 */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class HivePhaseLandingHandler {
    /** Запас на гравитацию этого тика плюс погрешность предсказания. */
    private static final double GRAVITY_MARGIN = 0.12D;
    /** Максимальный дип в клетку, который возвращаем на грань (дип одного тика). */
    private static final double SUBMERSION_WINDOW = 0.12D;

    private HivePhaseLandingHandler() {
    }

    @SubscribeEvent
    public static void onLivingTick(LivingEvent.LivingTickEvent event) {
        LivingEntity entity = event.getEntity();
        // Обе стороны: клиент живёт той же физикой и тем же кодом — иначе
        // клиент-предсказание провалилось бы в плоть до коррекции сервером.
        Level level = entity.level();
        Vec3 motion = entity.getDeltaMovement();
        if (motion.y >= 0.0D) return;
        if (!HiveBody.mayPhase(entity)) return;

        double feet = entity.getY();
        double nextFeet = feet + motion.y - GRAVITY_MARGIN;

        AABB bb = entity.getBoundingBox();
        int minX = Mth.floor(bb.minX + 0.05D);
        int maxX = Mth.floor(bb.maxX - 0.05D);
        int minZ = Mth.floor(bb.minZ + 0.05D);
        int maxZ = Mth.floor(bb.maxZ - 0.05D);

        int fromY = Mth.floor(Math.min(nextFeet, feet)) - 1;
        int toY = Mth.floor(feet) + 1;

        double top = Double.NEGATIVE_INFINITY;
        for (int x = minX; x <= maxX; x++) {
            for (int z = minZ; z <= maxZ; z++) {
                BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
                for (int y = toY; y >= fromY; y--) {
                    cursor.set(x, y, z);
                    if (!level.hasChunkAt(cursor)) continue;
                    if (!HiveBody.isHiveBody(level.getBlockState(cursor))) continue;
                    double surface = y + 1.0D;
                    if (surface <= nextFeet || surface > feet + SUBMERSION_WINDOW) continue;
                    if (surface > top) top = surface;
                }
            }
        }

        if (top == Double.NEGATIVE_INFINITY) return;
        entity.setPos(entity.getX(), top, entity.getZ());
        entity.setDeltaMovement(motion.x, 0.0D, motion.z);
        entity.fallDistance = 0.0F;
        entity.setOnGround(true);
    }
}
