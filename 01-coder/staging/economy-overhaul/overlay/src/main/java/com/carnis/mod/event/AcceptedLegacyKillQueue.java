package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;
import java.util.function.BooleanSupplier;

/** Best-effort late settlement, not an atomic receipt for player/world saves. Server thread only. */
public final class AcceptedLegacyKillQueue {
    private static final String ATTEMPTED = "carnis:legacy_kill_settlement_attempted";
    private record Pending(LivingEntity victim, UUID id, BooleanSupplier ready, Runnable settle) { }
    private static final Map<ServerLevel, Map<UUID, Pending>> PENDING = new WeakHashMap<>();
    private AcceptedLegacyKillQueue() { }
    public static void enqueue(ServerLevel level,LivingEntity victim,BooleanSupplier ready,Runnable settle) {
        if (level == null || victim == null || ready == null || settle == null || victim.isRemoved()
                || victim.level() != level || level.getEntity(victim.getUUID()) != victim
                || victim.getPersistentData().getBoolean(ATTEMPTED)) return;
        var id=victim.getUUID();
        PENDING.computeIfAbsent(level,ignored -> new HashMap<>()).putIfAbsent(id,new Pending(victim,id,ready,settle));
    }
    private static boolean dying(ServerLevel level,Pending item) {
        var victim=item.victim();
        return !victim.isRemoved() && !victim.isAlive() && victim.getPose() == Pose.DYING && victim.level() == level
                && item.id().equals(victim.getUUID()) && level.getEntity(item.id()) == victim;
    }
    public static void drain(ServerLevel level) {
        var pending=PENDING.remove(level); if(pending==null)return;
        for(var item:pending.values()) {
            try {
                if (!dying(level,item) || item.victim().getPersistentData().getBoolean(ATTEMPTED) || !item.ready().getAsBoolean()
                        || !dying(level,item) || item.victim().getPersistentData().getBoolean(ATTEMPTED)) continue;
                // Mark before external effects or sync callbacks; unknown outcomes are not retried.
                item.victim().getPersistentData().putBoolean(ATTEMPTED,true);
                item.settle().run();
            } catch(RuntimeException failure) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=legacy_kill_uncertain prey={} reason={} world_save_atomic=false",item.id(),failure.toString());
            }
        }
    }
    public static void unload(ServerLevel level) { PENDING.remove(level); }
}
