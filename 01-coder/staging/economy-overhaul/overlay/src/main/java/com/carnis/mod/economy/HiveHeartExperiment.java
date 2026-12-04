package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;
import java.util.UUID;

/** Operator-enabled, deliberately partial test path, not an automatic hive bootstrap. */
public final class HiveHeartExperiment {
    private HiveHeartExperiment() { }

    public static String activate(ServerLevel level, BlockPos pos) throws IOException {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (!level.hasChunkAt(pos) || !level.getBlockState(pos).is(com.carnis.mod.init.ModBlocks.PULSING_HEART.get())
                || !(level.getBlockEntity(pos) instanceof PulsingHeartBlockEntity heart)
                || heart.isRemoved() || !heart.economicIdentityValid() || heart.economicHiveId() != null)
            return "not an available unbound heart";
        HiveEconomyData data = HiveEconomyStore.openOrInitializeNewWorld(level);
        if (data.isWriteFailed() || data.block(pos.asLong()) != null) return "position already registered or store quarantined";
        long legacy = heart.getBiomass();
        UUID hive = UUID.randomUUID(), instance = UUID.randomUUID();
        if (!data.createHive(hive, 100) || !data.bindBlock(pos.asLong(), instance, hive, HiveOwnership.BlockKind.HEART)
                || !data.credit(hive, 150) || !heart.bindEconomicIdentity(hive, instance))
            throw new IllegalStateException("experimental heart setup failed; inspect snapshot");
        CarnisMod.LOGGER.info("[CarnisEconomy] event=debug_bind_heart dimension={} pos={} hive={} instance={} grant=150 reserve=100 legacy_balance_ignored={}",
                level.dimension(), pos, hive, instance, legacy);
        return "OK hive=" + hive + " balance=150 reserve=100; partial test mode";
    }
    public static HiveEconomyData checked(ServerLevel level, PulsingHeartBlockEntity heart) {
        if (level == null || heart == null || heart.isRemoved() || heart.getBlockPos() == null
                || !level.isInWorldBounds(heart.getBlockPos()) || !level.hasChunkAt(heart.getBlockPos())
                || level.getBlockEntity(heart.getBlockPos()) != heart) return null;
        try {
            HiveEconomyData data = HiveEconomyStore.attachExisting(level);
            var state = HiveGameDiagnostics.heart(level, heart.getBlockPos(), data);
            if (state.status() == HiveGameDiagnostics.Status.MATCH && !data.hasPendingPromotion(heart.economicHiveId())) return data;
            if (state.status() == HiveGameDiagnostics.Status.MATCH) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_unavailable pos={} status=pending_promotion hive={}", heart.getBlockPos(), heart.economicHiveId());
                return null;
            }
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_unavailable pos={} status={}", heart.getBlockPos(), state.status());
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=store_unavailable pos={} reason={}", heart.getBlockPos(), failure.toString());
        }
        return null;
    }
    public static long balance(ServerLevel level, PulsingHeartBlockEntity heart) {
        HiveEconomyData data = checked(level, heart);
        return data == null ? 0 : data.available(heart.economicHiveId());
    }
    public static boolean credit(ServerLevel level, PulsingHeartBlockEntity heart, long amount, String category) {
        HiveEconomyData data = checked(level, heart);
        if (data == null || amount <= 0) return false;
        UUID hive = heart.economicHiveId();
        boolean ok = data.credit(hive, amount);
        CarnisMod.LOGGER.info("[CarnisEconomy] event=credit category={} hive={} pos={} amount={} success={} balance={}",
                category, hive, heart.getBlockPos(), amount, ok, data.available(hive));
        return ok;
    }
    public static com.carnis.mod.world.BloodflowTransfer.Result offer(ServerLevel level,
            PulsingHeartBlockEntity heart, com.carnis.mod.capability.biomass.PlayerBiomassData player, long amount) {
        HiveEconomyData data = checked(level, heart);
        if (data == null || amount <= 0 || !DestructionFence.unclaimed(level,heart.getBlockPos()))
            return com.carnis.mod.world.BloodflowTransfer.Result.WRONG_ECONOMY;
        UUID hive = heart.economicHiveId();
        if (player.getBiomassPoints() < amount) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bloodflow_rejected hive={} reason=poor amount={} personal={}",
                    hive, amount, player.getBiomassPoints());
            return com.carnis.mod.world.BloodflowTransfer.Result.POOR;
        }
        if (amount > Long.MAX_VALUE - data.available(hive) - data.held(hive)) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bloodflow_rejected hive={} reason=overflow amount={}", hive, amount);
            return com.carnis.mod.world.BloodflowTransfer.Result.OVERFLOW;
        }
        if (!player.tryConsume(amount)) return com.carnis.mod.world.BloodflowTransfer.Result.POOR;
        try {
            if (!data.credit(hive, amount)) {
                // credit(false) is explicitly side-effect free; no world callback occurred.
                player.addBiomassPoints(amount);
                return com.carnis.mod.world.BloodflowTransfer.Result.OVERFLOW;
            }
            data.flushDurably();
            if (checked(level,heart) != data || !DestructionFence.unclaimed(level,heart.getBlockPos()))
                throw new IllegalStateException("heart changed during transfer");
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bloodflow hive={} pos={} amount={} balance={} world_save_atomic=false",
                    hive, heart.getBlockPos(), amount, data.available(hive));
            return com.carnis.mod.world.BloodflowTransfer.Result.SUCCESS;
        } catch (RuntimeException failure) {
            // Publication may have happened even when fsync failed. Never refund on uncertainty.
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bloodflow_uncertain hive={} pos={} amount={} reason={} world_save_atomic=false",
                    hive, heart.getBlockPos(), amount, failure.toString());
            return com.carnis.mod.world.BloodflowTransfer.Result.UNCERTAIN;
        }
    }
    public static boolean consumePrey(ServerLevel level, PulsingHeartBlockEntity heart, LivingEntity victim, boolean maw) {
        HiveEconomyData data = checked(level, heart);
        if (data == null) return false;
        var assessment = PreyClassifier.classify(victim);
        if (assessment.size() == null) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=prey_rejected hive={} prey={} reason={}",
                    heart.economicHiveId(), victim.getUUID(), assessment.reason());
            return false;
        }
        UUID hive = heart.economicHiveId();
        long before = data.available(hive);
        var method = maw ? PreyYieldPolicy.Method.MAW : PreyYieldPolicy.Method.POOL;
        try {
            boolean ok = data.consumePreyDurably(victim.getUUID(), hive, assessment.size(), method);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=prey method={} hive={} prey={} size={} success={} credited={} balance={}",
                    method, hive, victim.getUUID(), assessment.size(), ok, data.available(hive) - before, data.available(hive));
            return ok;
        } catch (IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=prey_error hive={} prey={} reason={} outcome_unknown=true world_save_atomic=false",
                    hive, victim.getUUID(), failure.toString());
            return false;
        }
    }
    /** The returned hold must be settled exactly once by the caller. */
    public static UUID reserve(ServerLevel level, PulsingHeartBlockEntity heart, long amount, String category) {
        return reserve(level, heart, amount, category, TreasuryLedger.Priority.GROWTH);
    }
    public static UUID reserve(ServerLevel level, PulsingHeartBlockEntity heart, long amount, String category,
                               TreasuryLedger.Priority priority) {
        HiveEconomyData data = checked(level, heart);
        if (data == null || amount <= 0) return null;
        UUID hive = heart.economicHiveId(), tx = UUID.randomUUID();
        boolean ok = data.tryReserve(hive, tx, amount, priority);
        CarnisMod.LOGGER.info("[CarnisEconomy] event=reserve category={} hive={} tx={} amount={} success={} available={} reserve={}",
                category, hive, tx, amount, ok, data.available(hive), data.reserve(hive));
        return ok ? tx : null;
    }
    public static void settle(ServerLevel level, PulsingHeartBlockEntity heart, UUID tx, boolean success, String category) {
        HiveEconomyData data = checked(level, heart);
        if (data == null || !(success ? data.commit(tx) : data.refund(tx)))
            throw new IllegalStateException("Cannot settle experimental hold " + tx);
        CarnisMod.LOGGER.info("[CarnisEconomy] event=settle category={} hive={} tx={} success={} balance={}",
                category, heart.economicHiveId(), tx, success, data.available(heart.economicHiveId()));
    }
}
