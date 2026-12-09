package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.util.UUID;

/** One cell from a specifically bound incubation host. Journal and chunk are not atomic. */
public final class SeedFleshEconomy {
    private SeedFleshEconomy() { }
    private static boolean sameSource(ServerLevel level, LivingEntity host, UUID hive) {
        return host != null && host.isAlive() && !host.isRemoved() && hive.equals(HiveFocusGame.memberHive(level, host));
    }
    private static boolean original(ServerLevel level, BlockPos pos, BlockState expected, HiveEconomyData data) {
        return level.isInWorldBounds(pos) && level.hasChunkAt(pos) && !expected.hasBlockEntity()
                && expected.equals(level.getBlockState(pos)) && level.getBlockEntity(pos) == null
                && data.block(pos.asLong()) == null;
    }
    /** Caller supplies a freshly validated rupture target; no mutation before durable hold. */
    public static boolean seed(ServerLevel level, LivingEntity host, BlockPos pos, BlockState expected) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (host == null || pos == null || expected == null || !host.isAlive() || host.isRemoved()) return false;
        UUID hive = HiveFocusGame.memberHive(level, host); if (hive == null) return false;
        UUID tx = UUID.randomUUID();
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive)
                    || data.hasPendingSpend(hive, HiveSpendJournal.Action.SEED_FLESH)
                    || !original(level, pos, expected, data)
                    || !OrganGrowthBudget.allows(level,data,hive,HiveSpendJournal.Action.SEED_FLESH.price())) return false;
            var plan = HiveSpendJournal.Plan.initialPriceAt(tx, hive, HiveSpendJournal.Action.SEED_FLESH, pos.asLong(), tx);
            var prepared = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=seed_prepare host={} pos={} hive={} tx={} result={}", host.getUUID(), pos, hive, tx, prepared);
            if (prepared != HiveSpendJournal.Result.APPLIED) return false;
            if (!sameSource(level, host, hive) || data.isWriteFailed() || data.hasPendingPromotion(hive)
                    || !original(level, pos, expected, data)) {
                settle(data, tx, false); return false; // We did not start any world mutation.
            }
            // From this point, arbitrary synchronous world callbacks may have occurred.
            if (!level.setBlockAndUpdate(pos, ModBlocks.LIVING_FLESH.get().defaultBlockState())) return uncertain(pos, hive, tx, "set_failed");
            if (!level.hasChunkAt(pos) || !level.getBlockState(pos).is(ModBlocks.LIVING_FLESH.get())
                    || !(level.getBlockEntity(pos) instanceof FleshTransitionBlockEntity flesh)
                    || flesh.isRemoved() || !flesh.economicIdentityValid() || flesh.economicHiveId() != null
                    || data.block(pos.asLong()) != null || !sameSource(level, host, hive)
                    || data.isWriteFailed() || data.hasPendingPromotion(hive)) return uncertain(pos, hive, tx, "world_changed");
            if (!flesh.bindEconomicIdentity(hive, tx)) return uncertain(pos, hive, tx, "identity");
            settle(data, tx, true);
            return true;
        } catch (IOException | RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=seed_error host={} pos={} hive={} tx={} reason={} outcome_unknown=true",
                    host.getUUID(), pos, hive, tx, failure.toString());
            return false;
        }
    }
    private static void settle(HiveEconomyData data, UUID tx, boolean success) {
        var result = data.settleSpend(tx, success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle seed " + tx);
        data.flushDurably();
    }
    private static boolean uncertain(BlockPos pos, UUID hive, UUID tx, String reason) {
        CarnisMod.LOGGER.info("[CarnisEconomy] event=seed_uncertain pos={} hive={} tx={} reason={} held=true world_save_atomic=false", pos, hive, tx, reason);
        return false;
    }
    /** Never let paid, malformed or missing tissue identity fall back to legacy growth/feeding. */
    public static boolean legacyFleshAllowed(ServerLevel level, BlockPos pos) {
        if (pos == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)) return false;
        if (!level.getBlockState(pos).is(ModBlocks.LIVING_FLESH.get())) return true;
        if (!(level.getBlockEntity(pos) instanceof FleshTransitionBlockEntity flesh)
                || flesh.isRemoved() || !flesh.economicIdentityValid() || flesh.economicHiveId() != null) return false;
        try {
            var data = HiveEconomyStore.attachIfInitialized(level);
            return data == null || !data.isWriteFailed() && !data.claimsSpendPosition(pos.asLong())
                    && !data.claimsPromotionPosition(pos.asLong());
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    /** Proof is the loaded physical NBT AND the committed journal at this exact coordinate. */
    public static UUID owner(ServerLevel level, BlockPos pos) { return ownerForSpend(level, pos, null); }
    public static UUID ownerForSpend(ServerLevel level, BlockPos pos, UUID allowedTx) {
        if (pos == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)
                || ReinfectBufferEconomy.kind(level.getBlockState(pos)) == null
                || !(level.getBlockEntity(pos) instanceof FleshTransitionBlockEntity flesh)
                || flesh.isRemoved() || !flesh.economicIdentityValid()
                || flesh.economicHiveId() == null || flesh.economicInstanceId() == null) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(flesh.economicHiveId())
                    || data.block(pos.asLong()) != null || (allowedTx == null ? data.claimsSpendPosition(pos.asLong()) : data.claimsSpendPositionExcept(pos.asLong(), allowedTx))
                    || data.claimsPromotionBlock(pos.asLong(), flesh.economicInstanceId())) return null;
            var entry = data.spend(flesh.economicInstanceId());
            if (entry == null || entry.state() != HiveSpendJournal.State.COMMITTED) return null;
            var plan = entry.plan();
            var kind = ReinfectBufferEconomy.kind(level.getBlockState(pos));
            boolean seed = (plan.action() == HiveSpendJournal.Action.SEED_FLESH
                    || plan.action() == HiveSpendJournal.Action.HEART_SEED_FLESH)
                    && kind == ReinfectBufferEconomy.FleshKind.LIVING && flesh.economicInstanceId().equals(plan.targetInstance());
            boolean reinfection = HiveSpendJournal.reinfectFace(plan.action()) != null
                    && ReinfectBufferEconomy.expectedInstance(plan.transaction(), kind).equals(plan.targetInstance());
            boolean validPrice = plan.action() == HiveSpendJournal.Action.HEART_SEED_FLESH ? plan.cost() == 0 : plan.cost() == 5;
            return (seed || reinfection) && validPrice && plan.targetPosition() != null
                    && plan.targetPosition().longValue() == pos.asLong() && flesh.economicInstanceId().equals(plan.transaction())
                    && flesh.economicHiveId().equals(plan.hive()) ? plan.hive() : null;
        } catch (IOException | IllegalStateException failure) { return null; }
    }
}
