package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.FleshIncineration;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Периодическое поджигание плоти у огня/лавы (2026-11-29).
 *
 * <p>Раньше поджиг случался только внутри {@code randomTick} живой/окремнелой
 * плоти с фиксированным шансом 0.35 за случайный тик — при обычной
 * randomTickSpeed это слишком редко, и игрок не видел, как плоть у лавы
 * загорается. Теперь раз в 5 секунд зоны вокруг игроков просматриваются
 * детерминированно: плоть рядом с огнём или лавой превращается в обугленную
 * с учётом адаптации Улья к огню ({@link FleshIncineration#igniteChance}).
 * Огнеупорная плоть не горит никогда; у Улья с очень высокой адаптацией к
 * огню шанс заражения/загорания минимальный, но не нулевой.
 *
 * <p>Сердце/Нексус для поджига не требуются: огонь не спрашивает разрешения.
 * {@code randomTick}-путь в {@code FleshBlock} сохранён как второй канал.
 */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class FleshFireIgnitionEvents {
    private static final int INTERVAL_TICKS = 100; // раз в 5 секунд
    private static final int RADIUS = 8;
    private static final int MAX_IGNITIONS_PER_SWEEP = 24;

    private FleshFireIgnitionEvents() {
    }

    @SubscribeEvent
    public static void onServerTick(TickEvent.ServerTickEvent event) {
        if (event.phase != TickEvent.Phase.END) {
            return;
        }
        if (event.getServer().getTickCount() % INTERVAL_TICKS != 0) {
            return;
        }
        for (ServerLevel level : event.getServer().getAllLevels()) {
            float chance = FleshIncineration.igniteChance(level);
            int ignited = 0;
            BlockPos.MutableBlockPos cursor = new BlockPos.MutableBlockPos();
            for (ServerPlayer player : level.players()) {
                BlockPos center = player.blockPosition();
                for (int x = -RADIUS; x <= RADIUS && ignited < MAX_IGNITIONS_PER_SWEEP; x++) {
                    for (int y = -RADIUS; y <= RADIUS && ignited < MAX_IGNITIONS_PER_SWEEP; y++) {
                        for (int z = -RADIUS; z <= RADIUS && ignited < MAX_IGNITIONS_PER_SWEEP; z++) {
                            cursor.set(center.getX() + x, center.getY() + y, center.getZ() + z);
                            if (!level.hasChunkAt(cursor) || level.isOutsideBuildHeight(cursor)) {
                                continue;
                            }
                            BlockState state = level.getBlockState(cursor);
                            if (!state.is(ModBlocks.LIVING_FLESH.get()) && !state.is(ModBlocks.OSSIFIED_FLESH.get())) {
                                continue; // огнеупорная и обугленная не горят; прочая плоть — не «тело» плоти
                            }
                            if (!FleshIncineration.exposedToFireOrLava(level, cursor)) {
                                continue;
                            }
                            if (level.random.nextFloat() >= chance) {
                                continue;
                            }
                            if (FleshIncineration.tryBurn(level, cursor.immutable(), state)) {
                                ignited++;
                            }
                        }
                    }
                }
                if (ignited >= MAX_IGNITIONS_PER_SWEEP) {
                    break;
                }
            }
        }
    }
}
