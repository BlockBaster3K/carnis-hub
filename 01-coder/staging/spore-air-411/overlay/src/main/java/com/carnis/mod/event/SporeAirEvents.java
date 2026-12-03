package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.capability.infection.PlayerInfectionApi;
import com.carnis.mod.init.ModParticles;
import com.carnis.mod.world.SporeAirData;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.ChunkPos;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.event.level.ChunkEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class SporeAirEvents {
    private SporeAirEvents() { }
    @SubscribeEvent public static void load(ChunkEvent.Load event) {
        if (event.getLevel() instanceof ServerLevel level)
            SporeAirData.get(level).chunkLoaded(event.getChunk().getPos().toLong());
    }
    @SubscribeEvent public static void unload(ChunkEvent.Unload event) {
        if (event.getLevel() instanceof ServerLevel level)
            SporeAirData.get(level).chunkUnloaded(event.getChunk().getPos().toLong());
    }
    @SubscribeEvent public static void worldTick(TickEvent.LevelTickEvent event) {
        if (event.phase == TickEvent.Phase.END && event.level instanceof ServerLevel level)
            SporeAirData.get(level).tick(level);
    }
    @SubscribeEvent public static void livingTick(LivingEvent.LivingTickEvent event) {
        LivingEntity entity = event.getEntity();
        if (!(entity.level() instanceof ServerLevel level) || !entity.isAlive() || entity.tickCount % 100 != 0) return;
        int air = SporeAirData.get(level).amount(entity.blockPosition());
        if (air < 250) return;
        if (entity instanceof ServerPlayer player) {
            if (player.isCreative() || player.isSpectator()) return;
            float dose = air >= 1000 ? 5.0F : air >= 750 ? 3.5F : air >= 500 ? 2.0F : 1.0F;
            PlayerInfectionApi.addExposure(player, dose);
        } else if (entity instanceof Mob && IncubationEvents.isEnvironmentEligible(entity)) {
            // Director chose existing incubation, not a separate percentage meter for mobs.
            InfectionHandler.beginEnvironment(entity);
        }
    }
    @SubscribeEvent public static void particles(TickEvent.PlayerTickEvent event) {
        if (event.phase != TickEvent.Phase.END || !(event.player instanceof ServerPlayer player)
                || !player.isAlive() || player.isSpectator()) return;
        ServerLevel level = player.serverLevel();
        int air = SporeAirData.get(level).amount(player.blockPosition());
        if (air < 250) return;
        int cadence = air >= 1000 ? 1 : air >= 750 ? 30 : air >= 500 ? 60 : 120;
        if (player.tickCount % cadence != 0) return;
        ChunkPos chunk = new ChunkPos(player.blockPosition());
        for (int attempt = 0; attempt < 4; attempt++) {
            int x = chunk.getMinBlockX() + level.random.nextInt(16);
            int z = chunk.getMinBlockZ() + level.random.nextInt(16);
            int y = player.blockPosition().getY() + level.random.nextInt(21) - 10;
            BlockPos p = new BlockPos(x, y, z);
            if (Math.abs((y + .5D) - player.getY()) > 10D || level.isOutsideBuildHeight(p)
                    || !level.isEmptyBlock(p)) continue;
            level.sendParticles(ModParticles.MIASMA_CLOUD.get(), x + .5D, y + .5D, z + .5D, 1, 0, 0, 0, 0);
            return;
        }
    }
}
