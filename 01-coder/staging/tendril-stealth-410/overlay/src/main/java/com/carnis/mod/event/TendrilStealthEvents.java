package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.ParasiticTendrilEntity;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.SwellGoal;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.entity.monster.Creeper;
import net.minecraftforge.event.entity.living.LivingChangeTargetEvent;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Concealment affects hostile targeting, not damage, explosions or players' manual attacks. */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class TendrilStealthEvents {
    private TendrilStealthEvents() { }
    private static boolean concealed(LivingEntity entity) {
        return entity instanceof ParasiticTendrilEntity tendril && tendril.isStealthed();
    }
    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void target(LivingChangeTargetEvent event) {
        if (!event.isCanceled() && !event.getEntity().level().isClientSide && concealed(event.getNewTarget()))
            event.setCanceled(true);
    }
    @SubscribeEvent
    public static void tick(LivingEvent.LivingTickEvent event) {
        if (event.getEntity() instanceof Mob mob && mob.level() instanceof ServerLevel) clearTarget(mob);
    }
    /** Close pursuers lose their target immediately instead of waiting for their next AI tick. */
    public static void clearNearbyTargets(ServerLevel level, ParasiticTendrilEntity tendril) {
        for (Mob mob : level.getEntitiesOfClass(Mob.class, tendril.getBoundingBox().inflate(32D),
                m -> m != tendril && m.isAlive())) clearTarget(mob);
    }
    private static void clearTarget(Mob mob) {
        if (concealed(mob.getTarget())) {
            // SwellGoal caches its own target; clearing Mob.target alone does NOT stop its fuse.
            if (mob instanceof Creeper creeper && !creeper.isIgnited()) {
                for (var goal : mob.goalSelector.getAvailableGoals())
                    if (goal.isRunning() && goal.getGoal() instanceof SwellGoal) goal.stop();
                creeper.setSwellDir(-1);
            }
            mob.setTarget(null);
        }
        var brain = mob.getBrain();
        if (brain.hasMemoryValue(MemoryModuleType.ATTACK_TARGET)
                && brain.getMemory(MemoryModuleType.ATTACK_TARGET).filter(TendrilStealthEvents::concealed).isPresent())
            brain.eraseMemory(MemoryModuleType.ATTACK_TARGET);
    }
}
