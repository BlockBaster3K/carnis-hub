package com.carnis.mod.event;

import net.minecraft.world.entity.player.Player;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import top.theillusivec4.curios.api.event.DropRulesEvent;
import top.theillusivec4.curios.api.type.capability.ICurio.DropRule;

/**
 * Curios slots never drop on death (3.12.0 field-accessory rule).
 *
 * <p>Registered only when Curios is present — see the guarded registration in
 * {@link com.carnis.mod.CarnisMod}. The hook relies on Curios' own drop logic:
 * {@code ALWAYS_KEEP} stacks are not removed from the curio handler on death,
 * and the handler is copied to the respawned player by Curios itself.
 *
 * <p>When the {@code keepInventory} gamerule is on, Curios keeps curio items anyway;
 * this override is a no-op then, which is fine: same behavior, two rules.
 */
public final class AccessoryKeepEvents {
    private AccessoryKeepEvents() {
    }

    @SubscribeEvent
    public static void keepCuriosOnDeath(DropRulesEvent event) {
        if (event.getEntity() instanceof Player) {
            event.addOverride(stack -> true, DropRule.ALWAYS_KEEP);
        }
    }
}
