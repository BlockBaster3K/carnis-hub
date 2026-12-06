package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.FleshVeinsBlock;
import com.carnis.mod.block.entity.FleshVeinsBlockEntity;
import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.MultifaceBlock;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** One t4 host conversion to one of the five physical buffer types. */
public final class AbsorbBufferEconomy {
    private AbsorbBufferEconomy() { }
    private static boolean loaded(ServerLevel level, BlockPos pos) { return pos != null && level.isInWorldBounds(pos) && level.hasChunkAt(pos); }
    private static boolean sameSource(ServerLevel level, BlockPos pos, Direction face, FleshVeinsBlockEntity source, UUID hive, UUID ownTx) {
        if (!loaded(level, pos) || level.getBlockEntity(pos) != source || source.isRemoved() || !source.absorptionPending()) return false;
        BlockState state = level.getBlockState(pos);
        return state.is(ModBlocks.FLESH_VEINS.get()) && FleshVeinsBlock.tierOf(state) == FleshVeinsBlock.MAX_TIER
                && MultifaceBlock.hasFace(state, face) && hive.equals(VeinGrowthEconomy.ownerForSpend(level, pos, ownTx));
    }
    private static boolean targetOriginal(ServerLevel level, BlockPos pos, BlockState original, HiveEconomyData data) {
        return loaded(level, pos) && !original.hasBlockEntity() && original.equals(level.getBlockState(pos))
                && level.getBlockEntity(pos) == null && data.block(pos.asLong()) == null;
    }
    /** toHost points from the vein to its host. Caller validates eligibility, shock and mapping. */
    public static boolean convert(ServerLevel level, BlockPos sourcePos, Direction toHost, BlockState original, BlockState replacement, BooleanSupplier validSite) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (!loaded(level, sourcePos) || toHost == null || original == null || replacement == null || validSite == null
                || !(level.getBlockEntity(sourcePos) instanceof FleshVeinsBlockEntity source)) return false;
        var kind = TissueBufferEconomy.kind(replacement); if (kind == null) return false;
        UUID hive = VeinGrowthEconomy.owner(level, sourcePos); if (hive == null) return false;
        BlockPos target = sourcePos.relative(toHost); UUID tx = UUID.randomUUID();
        try {
            var data = HiveEconomyStore.attachExisting(level);
            var action = HiveSpendJournal.absorbAction(toHost.getOpposite());
            UUID expectedInstance = TissueBufferEconomy.expectedInstance(tx, kind);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive) || data.hasPendingAbsorption(hive)
                    || !sameSource(level, sourcePos, toHost, source, hive, null) || !targetOriginal(level, target, original, data)
                    || !validSite.getAsBoolean() || !data.mayPrepareSpend(hive, action, target.asLong(), expectedInstance)) return false;
            var plan = HiveSpendJournal.Plan.initialPriceAt(tx, hive, action, target.asLong(), expectedInstance);
            var prepared = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=absorb_prepare source={} target={} hive={} tx={} kind={} cost={} result={}", sourcePos, target, hive, tx, kind, plan.cost(), prepared);
            if (prepared != HiveSpendJournal.Result.APPLIED) return false;
            if (data.isWriteFailed() || data.hasPendingPromotion(hive) || !sameSource(level, sourcePos, toHost, source, hive, tx)
                    || !targetOriginal(level, target, original, data) || !validSite.getAsBoolean()) {
                settle(data, tx, false); return false;
            }
            // World callbacks can remove or change the source. No automatic rollback/refund from here.
            if (!level.setBlockAndUpdate(target, replacement)) return uncertain(sourcePos, target, hive, tx, "set_failed");
            if (!loaded(level, target) || TissueBufferEconomy.kind(level.getBlockState(target)) != kind
                    || !(level.getBlockEntity(target) instanceof HiveStructureBlockEntity buffer) || buffer.isRemoved()
                    || !buffer.economicIdentityValid() || buffer.economicHiveId() != null || data.block(target.asLong()) != null
                    || !sameSource(level, sourcePos, toHost, source, hive, tx) || data.isWriteFailed() || data.hasPendingPromotion(hive))
                return uncertain(sourcePos, target, hive, tx, "world_changed");
            if (!buffer.bindEconomicBuffer(hive, tx)) return uncertain(sourcePos, target, hive, tx, "identity");
            settle(data, tx, true);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=absorb_settle source={} target={} hive={} tx={} world_save_atomic=false", sourcePos, target, hive, tx);
            return true;
        } catch (IOException | RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=absorb_error source={} target={} hive={} tx={} reason={} outcome_unknown=true", sourcePos, target, hive, tx, failure.toString());
            return false;
        }
    }
    private static void settle(HiveEconomyData data, UUID tx, boolean success) {
        var r = data.settleSpend(tx, success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (r != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle absorption " + tx);
        data.flushDurably();
    }
    private static boolean uncertain(BlockPos source, BlockPos target, UUID hive, UUID tx, String reason) {
        CarnisMod.LOGGER.info("[CarnisEconomy] event=absorb_uncertain source={} target={} hive={} tx={} reason={} held=true world_save_atomic=false", source, target, hive, tx, reason);
        return false;
    }
}
