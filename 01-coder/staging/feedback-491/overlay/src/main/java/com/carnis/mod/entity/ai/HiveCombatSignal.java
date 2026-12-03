package com.carnis.mod.entity.ai;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.HivemindLinkedMob;
import com.carnis.mod.init.ModSounds;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;

/** Coalesce target-acquisition sounds for the same enemy throughout an active fight. */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class HiveCombatSignal {
    // Five seconds with no loaded hive mob targeting this enemy ends the episode.
    private static final long QUIET_TICKS = 100L;
    private static final Map<ServerLevel, Map<UUID, Long>> ACTIVE = new WeakHashMap<>();
    private HiveCombatSignal() { }

    public static void alert(ServerLevel level, Mob caller, LivingEntity target, float pitch) {
        long now = level.getGameTime();
        Map<UUID, Long> episodes = ACTIVE.computeIfAbsent(level, ignored -> new HashMap<>());
        Long last = episodes.put(target.getUUID(), now);
        if (last == null || now < last || now - last > QUIET_TICKS)
            level.playSound(null, caller.blockPosition(), ModSounds.HIVE_SPAWN_ALERT.get(), SoundSource.HOSTILE, 1.0F, pitch);
        if (episodes.size() > 256) episodes.entrySet().removeIf(e -> now < e.getValue() || now - e.getValue() > QUIET_TICKS);
    }

    @SubscribeEvent public static void tick(LivingEvent.LivingTickEvent event) {
        if (!(event.getEntity() instanceof Mob mob) || !(mob instanceof HivemindLinkedMob)
                || !(mob.level() instanceof ServerLevel level) || !mob.isAlive()) return;
        Map<UUID, Long> episodes = ACTIVE.get(level);
        if (episodes == null || episodes.isEmpty()) return;
        LivingEntity target = mob.getTarget();
        UUID id = target != null && target.isAlive() ? target.getUUID() : HiveRelayDefenseGoal.orderedAttacker(mob);
        if (id == null) return;
        Long last = episodes.get(id);
        long now = level.getGameTime();
        if (last != null && now >= last && now - last <= QUIET_TICKS) episodes.put(id, now);
    }
}
