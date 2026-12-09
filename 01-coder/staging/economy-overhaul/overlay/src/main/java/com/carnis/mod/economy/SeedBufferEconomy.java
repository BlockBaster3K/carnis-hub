package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** One buffer seeded by a proven infected host; journal and chunk saves are not atomic. */
public final class SeedBufferEconomy {
    private SeedBufferEconomy() { }
    private static boolean sameSource(ServerLevel level, LivingEntity host, UUID hive) {
        return host != null && host.isAlive() && !host.isRemoved() && hive.equals(HiveFocusGame.memberHive(level, host));
    }
    private static boolean original(ServerLevel level, BlockPos pos, BlockState expected, HiveEconomyData data) {
        return level.isInWorldBounds(pos) && level.hasChunkAt(pos) && !expected.hasBlockEntity()
                && expected.equals(level.getBlockState(pos)) && level.getBlockEntity(pos) == null
                && data.block(pos.asLong()) == null;
    }
    public static boolean seed(ServerLevel level, LivingEntity host, BlockPos pos, BlockState expected,
                               BlockState replacement, BooleanSupplier validMapping) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (host == null || pos == null || expected == null || replacement == null || validMapping == null
                || !host.isAlive() || host.isRemoved()) return false;
        var kind = TissueBufferEconomy.kind(replacement);
        if (kind == null) return false;
        UUID hive = HiveFocusGame.memberHive(level, host);
        if (hive == null) return false;
        UUID tx = UUID.randomUUID();
        try {
            var data = HiveEconomyStore.attachExisting(level);
            UUID instance = TissueBufferEconomy.expectedInstance(tx, kind);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive)
                    || data.hasPendingSpend(hive, HiveSpendJournal.Action.SEED_BUFFER)
                    || !original(level, pos, expected, data) || !validMapping.getAsBoolean()
                    || !data.mayPrepareSpend(hive, HiveSpendJournal.Action.SEED_BUFFER, pos.asLong(), instance)
                    || !OrganGrowthBudget.allows(level,data,hive,HiveSpendJournal.Action.SEED_BUFFER.price())) return false;
            var plan = HiveSpendJournal.Plan.initialPriceAt(tx, hive, HiveSpendJournal.Action.SEED_BUFFER, pos.asLong(), instance);
            var result = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=seed_buffer_prepare host={} pos={} hive={} tx={} kind={} cost={} result={}", host.getUUID(), pos, hive, tx, kind, plan.cost(), result);
            if (result != HiveSpendJournal.Result.APPLIED) return false;
            if (!sameSource(level, host, hive) || data.isWriteFailed() || data.hasPendingPromotion(hive)
                    || !original(level, pos, expected, data) || !validMapping.getAsBoolean()) {
                settle(data, tx, false); return false;
            }
            if (!level.setBlockAndUpdate(pos, replacement)) return uncertain(pos, hive, tx, "set_failed");
            if (!level.hasChunkAt(pos) || !replacement.equals(level.getBlockState(pos))
                    || !(level.getBlockEntity(pos) instanceof HiveStructureBlockEntity buffer)
                    || buffer.isRemoved() || !buffer.economicIdentityValid() || buffer.economicHiveId() != null
                    || data.block(pos.asLong()) != null || !sameSource(level, host, hive)
                    || data.isWriteFailed() || data.hasPendingPromotion(hive)) return uncertain(pos, hive, tx, "world_changed");
            if (!buffer.bindEconomicBuffer(hive, tx)) return uncertain(pos, hive, tx, "identity");
            settle(data, tx, true);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=seed_buffer_settle pos={} hive={} tx={} kind={} world_save_atomic=false", pos, hive, tx, kind);
            return true;
        } catch (IOException | RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=seed_buffer_error host={} pos={} hive={} tx={} reason={} outcome_unknown=true", host.getUUID(), pos, hive, tx, failure.toString());
            return false;
        }
    }
    private static void settle(HiveEconomyData data, UUID tx, boolean success) {
        var result = data.settleSpend(tx, success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle seed buffer " + tx);
        data.flushDurably();
    }
    private static boolean uncertain(BlockPos pos, UUID hive, UUID tx, String reason) {
        CarnisMod.LOGGER.info("[CarnisEconomy] event=seed_buffer_uncertain pos={} hive={} tx={} reason={} held=true world_save_atomic=false", pos, hive, tx, reason);
        return false;
    }
}
