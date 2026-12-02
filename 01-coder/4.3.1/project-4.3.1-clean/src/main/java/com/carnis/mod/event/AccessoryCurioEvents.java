package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.compat.AccessoryFilters;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Always loaded. Everything here goes through {@link AccessoryFilters} and
 * {@code CuriosSupport}, so this class is safe with Curios absent.
 */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class AccessoryCurioEvents {
    private AccessoryCurioEvents() {
    }

    @SubscribeEvent
    public static void onPlayerTick(TickEvent.PlayerTickEvent event) {
        if (event.phase != TickEvent.Phase.END) return;
        Player player = event.player;
        if (!(player instanceof net.minecraft.server.level.ServerPlayer) || !player.isAlive()) return;
        if ((player.tickCount % 40) != 0) return;
        if (!AccessoryFilters.grantsFireImmunity(player)) return;
        if (player.hasEffect(MobEffects.FIRE_RESISTANCE)) return;
        player.addEffect(new MobEffectInstance(MobEffects.FIRE_RESISTANCE, 80, 0, false, false, true));
    }
}
