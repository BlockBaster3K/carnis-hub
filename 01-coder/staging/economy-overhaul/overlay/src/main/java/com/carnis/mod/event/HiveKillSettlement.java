package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.BiomassValued;
import com.carnis.mod.entity.HivemindLinkedMob;
import com.carnis.mod.economy.HiveEconomyStore;
import com.carnis.mod.economy.HiveFocusGame;
import com.carnis.mod.economy.PreyClassifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.level.LevelEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import java.io.IOException;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;

/** Defer the hive kill advance past cancellable death handlers. */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class HiveKillSettlement {
    private record Pending(LivingEntity victim, UUID prey, UUID hive) { }
    private static final Map<ServerLevel, Map<UUID, Pending>> PENDING = new WeakHashMap<>();
    private HiveKillSettlement() { }
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onDeath(LivingDeathEvent event) {
        LivingEntity victim = event.getEntity();
        if (event.isCanceled() || !(victim.level() instanceof ServerLevel level) || victim instanceof BiomassValued
                || !(event.getSource().getEntity() instanceof LivingEntity killer)
                || killer == victim || !(killer instanceof HivemindLinkedMob)
                || killer instanceof TamableAnimal tame && tame.getOwnerUUID() != null) return;
        if (killer.level() != level || level.getEntity(killer.getUUID()) != killer) return;
        UUID hive = HiveFocusGame.memberHive(level, killer);
        if (hive != null) PENDING.computeIfAbsent(level, ignored -> new HashMap<>())
                .putIfAbsent(victim.getUUID(), new Pending(victim, victim.getUUID(), hive));
    }
    @SubscribeEvent
    public static void onTick(TickEvent.LevelTickEvent event) {
        if (event.phase != TickEvent.Phase.END || !(event.level instanceof ServerLevel level)) return;
        var pending = PENDING.remove(level);
        if (pending == null) return;
        for (var item : pending.values()) {
            LivingEntity victim = item.victim();
            if (victim.isRemoved() || victim.isAlive() || victim.getPose() != Pose.DYING || victim.level() != level
                    || !item.prey().equals(victim.getUUID()) || level.getEntity(item.prey()) != victim) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=kill_rejected hive={} prey={} reason=not_dying", item.hive(), victim.getUUID());
                continue;
            }
            var assessment = PreyClassifier.classify(victim);
            if (assessment.size() == null) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=kill_rejected hive={} prey={} reason={}", item.hive(), victim.getUUID(), assessment.reason());
                continue;
            }
            try {
                var data = HiveEconomyStore.attachExisting(level);
                long before = data.available(item.hive());
                boolean ok = data.awardPreyKillDurably(victim.getUUID(), item.hive(), assessment.size());
                CarnisMod.LOGGER.info("[CarnisEconomy] event=kill hive={} prey={} size={} success={} credited={} balance={}",
                        item.hive(), victim.getUUID(), assessment.size(), ok, data.available(item.hive()) - before, data.available(item.hive()));
            } catch (IOException | IllegalStateException failure) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=kill_error hive={} prey={} reason={} outcome_unknown=true world_save_atomic=false", item.hive(), victim.getUUID(), failure.toString());
            }
        }
    }
    @SubscribeEvent
    public static void onUnload(LevelEvent.Unload event) {
        if (event.getLevel() instanceof ServerLevel level) PENDING.remove(level);
    }
}
