package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.FleshBulbBlock;
import com.carnis.mod.block.entity.FleshBulbBlockEntity;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** Natural bulb from verified owned living tissue; the world and treasury are not crash-atomic. */
public final class BulbGrowthEconomy {
    private record Source(UUID hive, UUID instance, FleshTransitionBlockEntity object, BlockState state) { }
    private BulbGrowthEconomy() { }
    private static boolean loaded(ServerLevel level, BlockPos pos) {
        return pos != null && level.isInWorldBounds(pos) && level.hasChunkAt(pos);
    }
    private static Source source(ServerLevel level, BlockPos pos, UUID allowedTx) {
        if (!loaded(level, pos) || !level.getBlockState(pos).is(ModBlocks.LIVING_FLESH.get())
                || !(level.getBlockEntity(pos) instanceof FleshTransitionBlockEntity tissue) || tissue.isRemoved()) return null;
        UUID hive = SeedFleshEconomy.ownerForSpend(level, pos, allowedTx);
        return hive == null || tissue.economicInstanceId() == null ? null
                : new Source(hive, tissue.economicInstanceId(), tissue, level.getBlockState(pos));
    }
    private static boolean unchangedSource(ServerLevel level, BlockPos pos, Source original, UUID tx) {
        Source now = source(level, pos, tx);
        return now != null && now.object() == original.object() && now.hive().equals(original.hive())
                && now.instance().equals(original.instance()) && now.state().equals(original.state());
    }
    private static boolean empty(ServerLevel level, BlockPos target, BlockState placed, HiveEconomyData data, UUID allowedTx) {
        if (!loaded(level, target) || !level.getBlockState(target).isAir() || level.getBlockEntity(target) != null
                || data.block(target.asLong()) != null || data.claimsPromotionPosition(target.asLong())
                || !placed.canSurvive(level, target)) return false;
        return allowedTx == null ? !data.claimsSpendPosition(target.asLong())
                : !data.claimsSpendPositionExcept(target.asLong(), allowedTx);
    }
    /** Caller supplies the unchanged local flora-cap and spacing predicate. */
    public static boolean grow(ServerLevel level, BlockPos flesh, BlockPos target, BlockState placed, BooleanSupplier validSite) {
        if (level == null || flesh == null || target == null || placed == null || validSite == null) return false;
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (!target.equals(flesh.above()) || !placed.is(ModBlocks.FLESH_BULB.get()) || placed.getValue(FleshBulbBlock.HANGING)) return false;
        Source original = source(level, flesh, null);
        if (original == null) return false;
        UUID tx = UUID.randomUUID(), hive = original.hive();
        var plan = new HiveSpendJournal.Plan(tx, hive, HiveSpendJournal.Action.GROW_BULB, 5,
                target.asLong(), tx, flesh.asLong(), original.instance());
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive)
                    || data.hasPendingSpend(hive, HiveSpendJournal.Action.GROW_BULB)
                    || !validSite.getAsBoolean() || !unchangedSource(level, flesh, original, null)
                    || !empty(level, target, placed, data, null) || !data.mayPrepareSpend(plan)
                    || !OrganGrowthBudget.allows(level, data, hive, plan.cost())) return false;
            var prepared = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_grow_prepare source={} source_instance={} target={} hive={} tx={} result={}",
                    flesh, original.instance(), target, hive, tx, prepared);
            if (prepared != HiveSpendJournal.Result.APPLIED) return false;
            if (data.isWriteFailed() || data.hasPendingPromotion(hive)
                    || !validSite.getAsBoolean() || !unchangedSource(level, flesh, original, tx)
                    || !empty(level, target, placed, data, tx)) {
                settle(data, tx, false); return false;
            }
            // Once called, callbacks can mutate the world even on false/exception: do not refund.
            if (!level.setBlockAndUpdate(target, placed)) return uncertain(flesh, target, hive, tx, "set_failed");
            if (!loaded(level, target) || !placed.equals(level.getBlockState(target)) || !placed.canSurvive(level, target)
                    || !(level.getBlockEntity(target) instanceof FleshBulbBlockEntity bulb) || bulb.isRemoved()
                    || !bulb.economicIdentityValid() || bulb.economicHiveId() != null
                    || data.block(target.asLong()) != null || data.claimsSpendPositionExcept(target.asLong(), tx)
                    || data.claimsPromotionPosition(target.asLong()) || data.isWriteFailed() || data.hasPendingPromotion(hive)
                    || !unchangedSource(level, flesh, original, tx)) return uncertain(flesh, target, hive, tx, "world_changed");
            if (!data.bindBlock(target.asLong(), tx, hive, HiveOwnership.BlockKind.ORGAN)
                    || !bulb.bindEconomicIdentity(hive, tx)) return uncertain(flesh, target, hive, tx, "identity");
            var indexed = data.block(target.asLong());
            if (!loaded(level, target) || !placed.equals(level.getBlockState(target)) || !placed.canSurvive(level, target)
                    || level.getBlockEntity(target) != bulb || bulb.isRemoved() || !hive.equals(bulb.economicHiveId())
                    || !tx.equals(bulb.economicInstanceId()) || indexed == null || indexed.kind() != HiveOwnership.BlockKind.ORGAN
                    || !hive.equals(indexed.hive()) || !tx.equals(indexed.instance())
                    || data.claimsSpendPositionExcept(target.asLong(), tx) || data.claimsPromotionPosition(target.asLong())
                    || data.isWriteFailed() || data.hasPendingPromotion(hive) || !unchangedSource(level, flesh, original, tx))
                return uncertain(flesh, target, hive, tx, "post_bind_changed");
            settle(data, tx, true);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_grow_settle source={} target={} hive={} tx={} world_save_atomic=false", flesh, target, hive, tx);
            return true;
        } catch (IOException | RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_grow_error source={} target={} hive={} tx={} reason={} outcome_unknown=true",
                    flesh, target, hive, tx, failure.toString());
            return false;
        }
    }
    private static void settle(HiveEconomyData data, UUID tx, boolean success) {
        var result = data.settleSpend(tx, success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle bulb growth " + tx);
        data.flushDurably();
    }
    private static boolean uncertain(BlockPos flesh, BlockPos target, UUID hive, UUID tx, String reason) {
        CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_grow_uncertain source={} target={} hive={} tx={} reason={} held=true world_save_atomic=false", flesh, target, hive, tx, reason);
        return false;
    }
}
