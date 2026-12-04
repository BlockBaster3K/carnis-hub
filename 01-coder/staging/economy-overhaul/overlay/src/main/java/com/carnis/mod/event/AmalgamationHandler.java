package com.carnis.mod.event;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.event.level.LevelEvent;

/**
 * The 4.11 automatic four-mob fusion uses dimension-wide biomass, can combine
 * different hives, and creates an unowned entity. The experimental economy has
 * no durable multi-participant fusion receipt yet. Keep the public entry points
 * inert rather than silently consuming members or producing a free amalgam.
 *
 * No Forge subscriber is registered here. Reintroducing fusion requires a
 * separately audited paid operation, not a switch back to the legacy handler.
 */
public final class AmalgamationHandler {
    public static final double SEARCH_RADIUS = 12.0D;
    public static final int REQUIRED_MOBS = 4;
    private AmalgamationHandler() { }
    public static void onDamage(LivingHurtEvent event) { }
    public static void onHighBiomassPulse(ServerLevel level, BlockPos heartPos) { }
    public static void onLevelTick(TickEvent.LevelTickEvent event) { }
    public static void onLevelUnload(LevelEvent.Unload event) { }
}
