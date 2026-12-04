package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.InfectedCreeperEntity;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.init.ModSounds;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraftforge.event.level.ExplosionEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class CarnisEvents {
    private CarnisEvents() {
    }

    @SubscribeEvent(priority = EventPriority.HIGH)
    public static void protectHiveTissueFromInfectedCreeper(ExplosionEvent.Detonate event) {
        var explosion = event.getExplosion();
        Entity exploder = explosion.getExploder();
        if (exploder == null) exploder = explosion.getIndirectSourceEntity();
        if (!(exploder instanceof InfectedCreeperEntity creeper)) return;

        // Creeper.explodeCreeper() is private in Minecraft 1.20.1; Detonate
        // is the Forge hook after the explosion has collected its impact set.
        if (event.getLevel() instanceof ServerLevel serverLevel) {
            serverLevel.playSound(null, creeper.getX(), creeper.getY(), creeper.getZ(),
                    ModSounds.CREEPER_RUPTURE.get(), SoundSource.HOSTILE, 1.0F, 1.0F);
        }

        event.getAffectedBlocks().removeIf(pos -> {
            var state = event.getLevel().getBlockState(pos);
            return state.is(ModBlocks.LIVING_FLESH.get())
                    || state.is(ModBlocks.FLESH_BULB.get())
                    || state.is(ModBlocks.CREEPING_TENDRILS.get())
                    || state.is(ModBlocks.SPORE_SPROUT.get())
                    || state.is(ModBlocks.NEURAL_MOSS.get())
                    || state.is(ModBlocks.PULSING_HEART.get())
                    || state.is(ModBlocks.OSSIFIED_FLESH.get())
                    || state.is(ModBlocks.CHARRED_FLESH.get())
                    || state.is(ModBlocks.FIREPROOF_FLESH.get())
                    || state.is(ModBlocks.FLESH_VEINS.get())
                    || state.is(ModBlocks.STOMACH_POOL.get())
                    || state.is(ModBlocks.NERVE_PILLAR.get())
                    || state.is(ModBlocks.SINEW_SPIKES.get())
                    || state.is(ModBlocks.PUSTULE_CLUSTER.get())
                    || state.is(ModBlocks.HIVE_EYE.get())
                    || state.is(ModBlocks.HIVE_MEMBRANE.get())
                    || state.is(ModBlocks.SYNAPSE_NODE.get())
                    || state.is(ModBlocks.INCUBATION_CYST.get())
                    || state.is(ModBlocks.PURIFIER_LAMP.get())
                    || state.is(ModBlocks.ACID_FLESH.get())
                    || state.is(ModBlocks.GASTRIC_BASIN_ANCHOR.get())
                    || state.is(ModBlocks.SPIRE_FLESH.get())
                    || state.is(ModBlocks.NERVE_DOME_SHELL.get())
                    || state.is(ModBlocks.ABYSSAL_MAW.get())
                    || state.is(ModBlocks.ALL_SEEING_EYE.get())
                    || state.is(ModBlocks.SENTINEL_SPIRE.get())
                    || state.is(ModBlocks.NERVE_DOME_CORE.get())
                    || state.is(ModBlocks.THORN_WHIP.get())
                    || state.is(ModBlocks.THORN_WHIP_TIP.get());
        });
    }
    // Пункт 2 фикс-листа владельца (2026-11-30): блоки взрывом НЕ защищаем — пусть
    // получают урон, как в ванилле. Сдвиг взрывом был не про блоки: Церебральный
    // Нексус — это моб (CerebralNexusEntity), которого взрыв отбрасывает, а
    // обнуление скорости на следующем тике оставляет его висеть в воздухе.
    // Фикс — на самой сущности (immobile knockback + якорь на исходную позицию).

}
