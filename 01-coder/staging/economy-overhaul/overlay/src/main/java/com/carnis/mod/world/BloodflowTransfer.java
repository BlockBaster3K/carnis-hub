package com.carnis.mod.world;

import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.capability.biomass.PlayerBiomassData;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import java.util.Objects;

/**
 * Bloodflow adapter: explicitly bound experimental hearts credit their hive;
 * unbound hearts still use the temporary legacy path. Player and economy saves
 * are separate, so this is not crash-atomic.
 */
public final class BloodflowTransfer {
    public enum Result { SUCCESS, POOR, HEART_UNAVAILABLE, WRONG_ECONOMY, OVERFLOW, UNCERTAIN }
    private static final java.util.Set<PlayerBiomassData> UNCERTAIN_PLAYERS = java.util.Collections.newSetFromMap(new java.util.WeakHashMap<>());
    private static final java.util.Set<PlayerBiomassData> IN_FLIGHT = java.util.Collections.newSetFromMap(new java.util.IdentityHashMap<>());
    private BloodflowTransfer() { }
    public static Result toLegacyHeart(ServerLevel server, BlockPos pos, PlayerBiomassData player, long amount) {
        Objects.requireNonNull(server); Objects.requireNonNull(pos); Objects.requireNonNull(player);
        if (!server.getServer().isSameThread()) throw new IllegalStateException("ritual outside server thread");
        if (amount <= 0) throw new IllegalArgumentException("nonpositive offering");
        if (UNCERTAIN_PLAYERS.contains(player)) return Result.UNCERTAIN;
        if (!IN_FLIGHT.add(player)) return Result.HEART_UNAVAILABLE;
        try {
            Result result=transfer(server,pos,player,amount);
            if (result == Result.UNCERTAIN) UNCERTAIN_PLAYERS.add(player);
            return result;
        } finally { IN_FLIGHT.remove(player); }
    }
    private static Result transfer(ServerLevel server,BlockPos pos,PlayerBiomassData player,long amount) {
        if (!server.isInWorldBounds(pos) || !server.hasChunkAt(pos)
                || !server.getBlockState(pos).is(com.carnis.mod.init.ModBlocks.PULSING_HEART.get())
                || !(server.getBlockEntity(pos) instanceof PulsingHeartBlockEntity heart)
                || heart.isRemoved() || !pos.equals(heart.getBlockPos())) return Result.HEART_UNAVAILABLE;
        if (!heart.economicIdentityValid() || heart.manualPlacementPending()) return Result.WRONG_ECONOMY;
        if (heart.economicHiveId() != null)
            return com.carnis.mod.economy.HiveHeartExperiment.offer(server, heart, player, amount);
        if (!legacyHeart(server,pos,heart)) return Result.WRONG_ECONOMY;
        if (player.getBiomassPoints() < amount) return Result.POOR;
        if (heart.getBiomass() > Long.MAX_VALUE - amount) return Result.OVERFLOW;
        long expected=heart.getBiomass()+amount;
        if (!player.tryConsume(amount)) return Result.POOR;
        try {
            heart.addBiomass(amount);
            if (legacyHeart(server,pos,heart) && heart.getBiomass()==expected) return Result.SUCCESS;
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=bloodflow_uncertain pos={} reason=legacy_heart_changed amount={} world_save_atomic=false",pos,amount);
            return Result.UNCERTAIN;
        } catch (RuntimeException failure) {
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=bloodflow_uncertain pos={} reason={} amount={} world_save_atomic=false",pos,failure.toString(),amount);
            return Result.UNCERTAIN;
        }
    }
    private static boolean legacyHeart(ServerLevel level,BlockPos pos,PulsingHeartBlockEntity heart) {
        return level.isInWorldBounds(pos) && level.hasChunkAt(pos)
                && level.getBlockState(pos).is(com.carnis.mod.init.ModBlocks.PULSING_HEART.get())
                && level.getBlockEntity(pos)==heart && !heart.isRemoved() && pos.equals(heart.getBlockPos())
                && heart.economicIdentityValid() && !heart.manualPlacementPending() && heart.economicHiveId()==null
                && com.carnis.mod.economy.DestructionFence.allowed(level,pos);
    }
}
