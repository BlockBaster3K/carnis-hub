package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.FleshBulbBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** A bound maggot purchases its cocoon; world, member and journal are not crash-atomic. */
public final class BulbConstructionEconomy {
    private BulbConstructionEconomy() { }
    private static boolean loaded(ServerLevel level, BlockPos pos) {
        return pos != null && level.isInWorldBounds(pos) && level.hasChunkAt(pos);
    }
    private static boolean member(ServerLevel level, LivingEntity maggot, UUID member, UUID hive, BlockPos origin) {
        return maggot.isAlive() && !maggot.isRemoved() && maggot.level() == level
                && member.equals(maggot.getUUID()) && level.getEntity(member) == maggot
                && origin.equals(maggot.blockPosition()) && hive.equals(HiveFocusGame.memberHive(level, maggot));
    }
    /** Normal supports cannot have a block entity; flesh uses the shared ownership and claim checks. */
    private record Support(BlockState ground, FleshSupportEconomy.Snapshot flesh) { }
    private static Support support(ServerLevel level, BlockPos pos, UUID hive) {
        BlockPos below = pos.below();
        if (!loaded(level, below)) return null;
        BlockState ground = level.getBlockState(below);
        if (ReinfectBufferEconomy.kind(ground) != null) {
            var flesh = FleshSupportEconomy.captureAnyFlesh(level, below, hive, null);
            return flesh == null ? null : new Support(ground, flesh);
        }
        return ground.hasBlockEntity() || level.getBlockEntity(below) != null ? null : new Support(ground, null);
    }
    private static boolean sameSupport(ServerLevel level, BlockPos pos, UUID hive, Support support, UUID allowedTx) {
        if (support == null || !loaded(level, pos.below()) || !support.ground().equals(level.getBlockState(pos.below()))) return false;
        return support.flesh() == null ? !support.ground().hasBlockEntity() && level.getBlockEntity(pos.below()) == null
                : FleshSupportEconomy.sameAnyFlesh(level, support.flesh(), hive, allowedTx);
    }
    private static boolean original(ServerLevel level, BlockPos pos, Support support, UUID hive, BlockState placed,
                                    HiveEconomyData data, UUID allowedTx) {
        BlockPos below = pos.below();
        if (!loaded(level, pos) || !sameSupport(level, pos, hive, support, allowedTx) || !level.getBlockState(pos).isAir()
                || level.getBlockEntity(pos) != null || !placed.canSurvive(level, pos)
                || data.block(pos.asLong()) != null || data.block(below.asLong()) != null
                || data.claimsPromotionPosition(pos.asLong()) || data.claimsPromotionPosition(below.asLong())) return false;
        return allowedTx == null ? !data.claimsSpendPosition(pos.asLong()) && !data.claimsSpendPosition(below.asLong())
                : !data.claimsSpendPositionExcept(pos.asLong(), allowedTx) && !data.claimsSpendPositionExcept(below.asLong(), allowedTx);
    }
    /** Side-effect-free selection hint; never replaces the checks and durable hold in build. */
    public static boolean mayBuild(ServerLevel level, BlockPos pos, LivingEntity maggot, BlockState placed) {
        if (level == null || pos == null || maggot == null || placed == null || !placed.is(ModBlocks.FLESH_BULB.get())
                || !loaded(level, pos) || !loaded(level, pos.below())) return false;
        UUID hive = HiveFocusGame.memberHive(level, maggot), member = maggot.getUUID();
        if (hive == null || !member(level, maggot, member, hive, maggot.blockPosition())) return false;
        try {
            var data = HiveEconomyStore.attachExisting(level); var snapshot = support(level, pos, hive);
            var tx = UUID.randomUUID();
            var plan = new HiveSpendJournal.Plan(tx, hive, HiveSpendJournal.Action.BUILD_BULB, 5,
                    pos.asLong(), tx, maggot.blockPosition().asLong(), member);
            return !data.isWriteFailed() && !data.hasPendingPromotion(hive)
                    && !data.hasPendingSpend(hive, HiveSpendJournal.Action.BUILD_BULB)
                    && !data.hasConsumedBulbBuilder(member) && original(level, pos, snapshot, hive, placed, data, null)
                    && data.mayPrepareSpend(plan);
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    public static boolean build(ServerLevel level, BlockPos pos, LivingEntity maggot, BlockState placed, BooleanSupplier validSite) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (pos == null || maggot == null || placed == null || validSite == null || !placed.is(ModBlocks.FLESH_BULB.get())
                || !loaded(level, pos) || !loaded(level, pos.below())) return false;
        UUID hive = HiveFocusGame.memberHive(level, maggot), member = maggot.getUUID();
        if (hive == null) return false;
        BlockPos origin = maggot.blockPosition().immutable();
        if (!member(level, maggot, member, hive, origin)) return false;
        Support support = support(level, pos, hive);
        UUID tx = UUID.randomUUID();
        var plan = new HiveSpendJournal.Plan(tx, hive, HiveSpendJournal.Action.BUILD_BULB, 5,
                pos.asLong(), tx, origin.asLong(), member);
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive)
                    || data.hasPendingSpend(hive, HiveSpendJournal.Action.BUILD_BULB)
                    || data.hasConsumedBulbBuilder(member) || !original(level, pos, support, hive, placed, data, null)
                    || !validSite.getAsBoolean() || !data.mayPrepareSpend(plan)
                    || !OrganGrowthBudget.allows(level, data, hive, plan.cost())) return false;
            var prepared = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_build_prepare member={} pos={} hive={} tx={} result={}", member, pos, hive, tx, prepared);
            if (prepared != HiveSpendJournal.Result.APPLIED) return false;
            if (data.isWriteFailed() || data.hasPendingPromotion(hive) || !member(level, maggot, member, hive, origin)
                    || !original(level, pos, support, hive, placed, data, tx) || !validSite.getAsBoolean()) {
                settle(data, tx, false); return false; // No world action has started.
            }
            // A callback may have effects even if the setter rejects or throws: retain the hold.
            if (!level.setBlockAndUpdate(pos, placed)) return uncertain(pos, hive, tx, "set_failed");
            if (!loaded(level, pos) || !sameSupport(level, pos, hive, support, tx)
                    || !level.getBlockState(pos).is(ModBlocks.FLESH_BULB.get())
                    || !(level.getBlockEntity(pos) instanceof FleshBulbBlockEntity bulb)
                    || bulb.isRemoved() || !bulb.economicIdentityValid() || bulb.economicHiveId() != null
                    || data.block(pos.asLong()) != null || data.block(pos.below().asLong()) != null
                    || !placed.canSurvive(level, pos)
                    || data.claimsSpendPositionExcept(pos.asLong(), tx) || data.claimsSpendPositionExcept(pos.below().asLong(), tx)
                    || data.claimsPromotionPosition(pos.asLong()) || data.claimsPromotionPosition(pos.below().asLong())
                    || data.isWriteFailed() || data.hasPendingPromotion(hive) || !member(level, maggot, member, hive, origin)) return uncertain(pos, hive, tx, "world_changed");
            if (!data.bindBlock(pos.asLong(), tx, hive, HiveOwnership.BlockKind.ORGAN)
                    || !bulb.bindEconomicIdentity(hive, tx)) return uncertain(pos, hive, tx, "identity");
            if (!loaded(level, pos) || level.getBlockEntity(pos) != bulb || bulb.isRemoved()
                    || !level.getBlockState(pos).is(ModBlocks.FLESH_BULB.get())
                    || !sameSupport(level, pos, hive, support, tx) || data.block(pos.below().asLong()) != null
                    || data.claimsSpendPositionExcept(pos.asLong(), tx) || data.claimsSpendPositionExcept(pos.below().asLong(), tx)
                    || data.claimsPromotionPosition(pos.asLong()) || data.claimsPromotionPosition(pos.below().asLong())
                    || data.isWriteFailed() || data.hasPendingPromotion(hive) || !member(level, maggot, member, hive, origin)
                    || !hive.equals(bulb.economicHiveId()) || !tx.equals(bulb.economicInstanceId()))
                return uncertain(pos, hive, tx, "post_bind_changed");
            settle(data, tx, true);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_build_settle member={} pos={} hive={} tx={} world_save_atomic=false", member, pos, hive, tx);
            return true;
        } catch (IOException | RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_build_error member={} pos={} hive={} tx={} reason={} outcome_unknown=true", member, pos, hive, tx, failure.toString());
            return false;
        }
    }
    private static void settle(HiveEconomyData data, UUID tx, boolean success) {
        var result = data.settleSpend(tx, success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle bulb build " + tx);
        data.flushDurably();
    }
    private static boolean uncertain(BlockPos pos, UUID hive, UUID tx, String reason) {
        CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_build_uncertain pos={} hive={} tx={} reason={} held=true world_save_atomic=false", pos, hive, tx, reason);
        return false;
    }
    /** Prevent unbound output of incomplete economic operations from hatching for free. */
    public static boolean legacyHatchAllowed(ServerLevel level, BlockPos pos, FleshBulbBlockEntity bulb) {
        if (!loaded(level, pos) || level.getBlockEntity(pos) != bulb || bulb == null || bulb.isRemoved()
                || !level.getBlockState(pos).is(ModBlocks.FLESH_BULB.get()) || !bulb.economicIdentityValid()
                || bulb.economicHiveId() != null) return false;
        try {
            var data = HiveEconomyStore.attachIfInitialized(level);
            return data == null || !data.isWriteFailed() && data.block(pos.asLong()) == null
                    && !data.claimsSpendPosition(pos.asLong()) && !data.claimsPromotionPosition(pos.asLong());
        } catch (IOException | IllegalStateException failure) { return false; }
    }
}
