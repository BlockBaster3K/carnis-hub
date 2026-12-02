package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Заражение от долгого пребывания на блоках улья (2026-11-29).
 *
 * <p>Любой моб, не принадлежащий Carnis (см. {@link IncubationEvents#isEnvironmentEligible}),
 * постояв на блоках улья <b>в общей сложности 60 секунд</b>, заражается —
 * по той же механике, что и щупало (стадии инкубации, разрыв, исход в
 * заражённого или в разложение), но без личинок при смерти: только останки.
 *
 * <p>«В общей сложности» — счётчик накопительный: моб может сходить с плоти
 * и возвращаться; время суммируется (проверка раз в {@value #CHECK_INTERVAL} тиков).
 * Свойство хранится в persistent data моба и переживает перезагрузку мира.
 *
 * <p>Считается «стояние» либо на блоке плоти/улья под ногами (feet-1), либо
 * внутри него (feet) — например, в заражённой слизи.
 */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class EnvironmentInfectionEvents {
    /** 60 секунд суммарного пребывания (в тиках). */
    private static final int REQUIRED_TICKS = 1200;
    /** Шаг проверки/начисления, в тиках. */
    private static final int CHECK_INTERVAL = 5;
    private static final String CONTACT_TICKS = "carnis:hive_contact_ticks";

    private EnvironmentInfectionEvents() {
    }

    @SubscribeEvent
    public static void onLivingTick(LivingEvent.LivingTickEvent event) {
        if (!(event.getEntity() instanceof Mob mob) || !(mob.level() instanceof ServerLevel level)
                || level.isClientSide || mob.isDeadOrDying()) {
            return;
        }
        if (mob.tickCount % CHECK_INTERVAL != 0) {
            return;
        }
        CompoundTag tag = mob.getPersistentData();
        if (tag.getInt(InfectionHandler.STAGE) > 0) {
            return; // уже заражён (щупалом или отсюда же)
        }
        if (!IncubationEvents.isEnvironmentEligible(mob)) {
            return; // моб улья / приручённый / босс / чужой мир не трогаем
        }
        BlockPos feet = mob.blockPosition();
        if (!isHiveBlock(level, feet) && !isHiveBlock(level, feet.below())) {
            return; // вне контакта: счётчик НЕ сбрасывается — накопление «в общей сложности»
        }
        int contact = tag.getInt(CONTACT_TICKS) + CHECK_INTERVAL;
        if (contact >= REQUIRED_TICKS) {
            tag.remove(CONTACT_TICKS);
            InfectionHandler.beginEnvironment(mob);
            return;
        }
        tag.putInt(CONTACT_TICKS, contact);
    }

    private static boolean isHiveBlock(ServerLevel level, BlockPos pos) {
        if (level.isOutsideBuildHeight(pos) || !level.hasChunkAt(pos)) {
            return false;
        }
        BlockState state = level.getBlockState(pos);
        return state.is(com.carnis.mod.init.ModBlockTags.HIVE_BLOCKS);
    }
}
