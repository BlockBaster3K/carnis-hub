package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.HiveBody;
import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Запрещает «замурованному» урону срабатывать внутри тела улья.
 *
 * <p>Сущность в плоти стоит в пустоте коллизии (см. {@code HiveBody}), но
 * правила задыхания смотрят не на коллизию: {@code in_wall} срабатывает по
 * голове. С 3.11.0 урон отменялся только когда клетка ступней — тело улья;
 * этого не хватало: сущность, чьи ступни снаружи, а голова внутри (выход
 * головы из массы, порог входа), получала урон и умирала (обратная связь
 * заказчика, 2026-11-28). С 3.11.1 проверяется ВЕСЬ ограничивающий объём:
 * достаточно одного блока улья в любом его углу.
 *
 * <p>Отменяем только {@code in_wall} — остальной урон внутри плоти (лава,
 * магия, оружие) действует в полную силу.
 */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class HivePhasingDamageHandler {
    private HivePhasingDamageHandler() {
    }

    @SubscribeEvent(priority = EventPriority.HIGH)
    public static void onHurt(LivingHurtEvent event) {
        if (event.isCanceled() || event.getAmount() <= 0.0F) return;
        LivingEntity entity = event.getEntity();
        if (entity.level().isClientSide) return;
        if (!event.getSource().is(DamageTypes.IN_WALL)) return;
        if (!HiveBody.mayPhase(entity)) return;
        if (touchesHive(entity.level(), entity.getBoundingBox())) {
            event.setCanceled(true);
        }
    }

    /** Есть ли в ограничивающем объёме хоть один блок тела улья. */
    private static boolean touchesHive(Level level, AABB bb) {
        int minX = Mth.floor(bb.minX);
        int maxX = Mth.floor(bb.maxX);
        int minY = Mth.floor(bb.minY);
        int maxY = Mth.floor(bb.maxY);
        int minZ = Mth.floor(bb.minZ);
        int maxZ = Mth.floor(bb.maxZ);
        // Объём мал (радиус сущности ≤ 1 блок) — перебор допустим.
        BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
        for (int x = minX; x <= maxX; x++) {
            for (int y = minY; y <= maxY; y++) {
                for (int z = minZ; z <= maxZ; z++) {
                    cursor.set(x, y, z);
                    if (!level.hasChunkAt(cursor)) continue;
                    BlockState state = level.getBlockState(cursor);
                    if (HiveBody.isHiveBody(state)) return true;
                }
            }
        }
        return false;
    }
}
