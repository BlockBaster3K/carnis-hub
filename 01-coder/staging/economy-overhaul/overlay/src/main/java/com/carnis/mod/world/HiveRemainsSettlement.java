package com.carnis.mod.world;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.BiomassRemainsBlockEntity;
import com.carnis.mod.economy.HiveEconomyData;
import com.carnis.mod.economy.DestructionFence;
import com.carnis.mod.economy.HiveEconomyStore;
import com.carnis.mod.economy.HiveFocusGame;
import com.carnis.mod.economy.PreyYieldPolicy;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraftforge.event.ForgeEventFactory;
import java.io.IOException;
import java.util.UUID;

/** Provenanced feeding only. The receipt and world/feeder saves are not crash-atomic. */
public final class HiveRemainsSettlement {
    private record Candidate(HiveEconomyData data, UUID hive, UUID member, UUID prey, PreyYieldPolicy.Size size,
                             BiomassRemainsBlockEntity remains) { }
    private HiveRemainsSettlement() { }

    /** Read-only target filter. No griefing event, chunk load, credit, or block mutation. */
    public static boolean mayConsume(ServerLevel level, Mob eater, BlockPos pos) {
        return candidate(level, eater, pos) != null;
    }
    private static Candidate candidate(ServerLevel level, Mob eater, BlockPos pos) {
        if (level == null || eater == null || !eater.isAlive() || eater.isRemoved() || eater.level() != level
                || level.getEntity(eater.getUUID()) != eater || pos == null || !DestructionFence.allowed(level, pos)
                || !level.hasChunkAt(pos) || level.isOutsideBuildHeight(pos)
                || !level.getBlockState(pos).is(ModBlocks.BIOMASS_REMAINS.get())
                || !(level.getBlockEntity(pos) instanceof BiomassRemainsBlockEntity remains)
                || remains.isRemoved() || remains.prey() == null || remains.preySize() == null) return null;
        UUID hive = HiveFocusGame.memberHive(level, eater);
        if (hive == null) return null;
        UUID prey = remains.prey(); var size = remains.preySize();
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive)) return null;
            var prior = data.preyReceipt(prey);
            if (prior != null && (prior.finalized() || !hive.equals(prior.owner()) || prior.size() != size)) return null;
            long paid = prior == null ? 0 : prior.paid();
            long amount = PreyYieldPolicy.remaining(size, PreyYieldPolicy.Method.FEEDING, paid);
            if (amount > Long.MAX_VALUE - data.available(hive) - data.held(hive)) return null;
            return new Candidate(data, hive, eater.getUUID(), prey, size, remains);
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    public static boolean consume(ServerLevel level, Mob eater, BlockPos pos) {
        Candidate before = candidate(level, eater, pos);
        if (before == null || !ForgeEventFactory.getMobGriefingEvent(level, eater)) return false;
        // The Forge hook can mutate world or ownership: validate again without trusting the old block entity.
        Candidate current = candidate(level, eater, pos);
        if (current == null || current.data() != before.data() || current.remains() != before.remains()
                || !current.hive().equals(before.hive()) || !current.member().equals(before.member()) || !current.prey().equals(before.prey())
                || current.size() != before.size()) return false;
        try {
            if (!level.removeBlock(pos, false)) return false;
            // Removal invokes arbitrary callbacks. No reward/progress on an ambiguous replacement,
            // an invalid or moved feeder, a newly claimed cell, or a quarantined ledger.
            if (!level.hasChunkAt(pos) || !level.getBlockState(pos).isAir() || level.getBlockEntity(pos) != null
                    || !eater.isAlive() || eater.isRemoved() || eater.level() != level || !current.member().equals(eater.getUUID())
                    || level.getEntity(current.member()) != eater || !current.prey().equals(current.remains().prey())
                    || current.size() != current.remains().preySize() || !current.hive().equals(HiveFocusGame.memberHive(level, eater))
                    || current.data().isWriteFailed() || current.data().hasPendingPromotion(current.hive())
                    || !DestructionFence.allowed(level, pos)) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=feeding_uncertain hive={} prey={} pos={} reason=post_remove_changed world_save_atomic=false", current.hive(), current.prey(), pos);
                return false;
            }
            long balance = current.data().available(current.hive());
            boolean ok = current.data().consumePreyDurably(current.prey(), current.hive(), current.size(), PreyYieldPolicy.Method.FEEDING);
            if (!ok) return false;
            // The durable receipt and credit share one snapshot, not a world transaction.
            CarnisMod.LOGGER.info("[CarnisEconomy] event=feeding hive={} member={} prey={} pos={} success=true credited={} balance={} world_save_atomic=false",
                    current.hive(), eater.getUUID(), current.prey(), pos, current.data().available(current.hive()) - balance, current.data().available(current.hive()));
            return true;
        } catch (RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=feeding_error hive={} prey={} pos={} reason={} outcome_unknown=true world_save_atomic=false",
                    current.hive(), current.prey(), pos, failure.toString());
            return false;
        }
    }
}
