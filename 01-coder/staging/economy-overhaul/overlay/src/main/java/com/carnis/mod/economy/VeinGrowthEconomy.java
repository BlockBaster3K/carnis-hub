package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.FleshVeinsBlockEntity;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.block.HiveBody;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.world.infection.VeinTierEngine;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.MultifaceBlock;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** Journaled new vein cells only, sourced from a verified loaded tissue or vein. */
public final class VeinGrowthEconomy {
    private VeinGrowthEconomy() { }
    private static boolean loaded(ServerLevel level, BlockPos pos) { return pos != null && level.isInWorldBounds(pos) && level.hasChunkAt(pos); }
    public static boolean legacyVeinAllowed(ServerLevel level, BlockPos pos) {
        if (!loaded(level, pos) || !level.getBlockState(pos).is(ModBlocks.FLESH_VEINS.get())
                || !(level.getBlockEntity(pos) instanceof FleshVeinsBlockEntity vein) || vein.isRemoved()
                || !vein.economicIdentityValid() || vein.economicHiveId() != null) return false;
        try {
            var data = HiveEconomyStore.attachIfInitialized(level);
            return data == null || !data.isWriteFailed() && !data.claimsSpendPosition(pos.asLong())
                    && !data.claimsPromotionPosition(pos.asLong());
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    public static UUID owner(ServerLevel level, BlockPos pos) { return ownerForSpend(level, pos, null); }
    /** Only the action already holding the source may ignore its own spatial claim. */
    public static UUID ownerForSpend(ServerLevel level, BlockPos pos, UUID allowedTx) {
        if (!loaded(level, pos)) return null;
        if (level.getBlockState(pos).is(ModBlocks.LIVING_FLESH.get())) return SeedFleshEconomy.ownerForSpend(level, pos, allowedTx);
        if (level.getBlockState(pos).is(ModBlocks.VEINED_SOIL.get())) return TissueBufferEconomy.ownerForSpend(level, pos, allowedTx);
        if (!level.getBlockState(pos).is(ModBlocks.FLESH_VEINS.get())
                || !(level.getBlockEntity(pos) instanceof FleshVeinsBlockEntity vein) || vein.isRemoved()
                || !vein.economicIdentityValid() || vein.economicHiveId() == null || vein.economicInstanceId() == null) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(vein.economicHiveId()) || data.block(pos.asLong()) != null
                    || (allowedTx == null ? data.claimsSpendPosition(pos.asLong()) : data.claimsSpendPositionExcept(pos.asLong(), allowedTx)) || data.claimsPromotionBlock(pos.asLong(), vein.economicInstanceId())) return null;
            var e = data.spend(vein.economicInstanceId());
            if (e == null || e.state() != HiveSpendJournal.State.COMMITTED) return null;
            var p = e.plan();
            return HiveSpendJournal.veinFace(p.action()) != null && supported(level, pos, HiveSpendJournal.veinFace(p.action()))
                    && MultifaceBlock.hasFace(level.getBlockState(pos), HiveSpendJournal.veinFace(p.action()))
                    && HiveSpendJournal.validGrowthReceipt(p.action(), p.cost()) && p.targetPosition() != null
                    && p.targetPosition().longValue() == pos.asLong() && vein.economicInstanceId().equals(p.transaction())
                    && vein.economicInstanceId().equals(p.targetInstance()) && vein.economicHiveId().equals(p.hive()) ? p.hive() : null;
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    private static boolean supported(ServerLevel level, BlockPos target, Direction face) {
        BlockPos supportPos = target.relative(face);
        if (!loaded(level, supportPos)) return false;
        BlockState support = level.getBlockState(supportPos);
        return !support.isAir() && !HiveBody.isFlesh(support)
                && (support.isFaceSturdy(level, supportPos, face.getOpposite()) || support.isSolidRender(level, supportPos));
    }
    private record Support(BlockState state, Object entity, boolean buffer) { }
    private static Support captureSupport(ServerLevel level, BlockPos target, Direction face, UUID hive) {
        if (!supported(level, target, face)) return null;
        BlockPos pos = target.relative(face);
        BlockState state = level.getBlockState(pos);
        Object entity = level.getBlockEntity(pos);
        boolean buffer = TissueBufferEconomy.kind(state) != null;
        if (buffer && !hive.equals(TissueBufferEconomy.owner(level, pos))) return null;
        if (!buffer && entity != null) return null;
        return new Support(state, entity, buffer);
    }
    private static boolean sameSupport(ServerLevel level, BlockPos target, Direction face, Support expected, UUID hive, UUID tx) {
        BlockPos support = target.relative(face);
        return loaded(level, support) && expected.state().equals(level.getBlockState(support))
                && level.getBlockEntity(support) == expected.entity() && supported(level, target, face)
                && (!expected.buffer() || hive.equals(TissueBufferEconomy.ownerForSpend(level, support, tx)));
    }
    private static boolean empty(ServerLevel level, BlockPos pos, HiveEconomyData data) {
        return loaded(level, pos) && level.getBlockState(pos).isAir() && level.getBlockEntity(pos) == null && data.block(pos.asLong()) == null;
    }
    private record Source(UUID hive, UUID instance, Object entity) { }
    private static Source captureSource(ServerLevel level, BlockPos pos, UUID allowedTx) {
        UUID hive = ownerForSpend(level, pos, allowedTx); if (hive == null) return null;
        Object entity = level.getBlockEntity(pos);
        UUID instance = entity instanceof FleshTransitionBlockEntity flesh ? flesh.economicInstanceId()
                : entity instanceof FleshVeinsBlockEntity vein ? vein.economicInstanceId()
                : entity instanceof HiveStructureBlockEntity buffer ? buffer.economicInstanceId() : null;
        return instance == null ? null : new Source(hive, instance, entity);
    }
    private static boolean sameSource(ServerLevel level, BlockPos pos, Source source, UUID allowedTx) {
        Source now = captureSource(level, pos, allowedTx);
        return now != null && source.entity() == now.entity() && source.hive().equals(now.hive())
                && source.instance().equals(now.instance());
    }
    /** Caller revalidates original host/anchor/geometry; false after world mutation is never a refund. */
    public static boolean grow(ServerLevel level, BlockPos source, BlockPos target, Direction face, BlockState placed, BooleanSupplier validSite) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (source == null || target == null || face == null || placed == null || validSite == null
                || !placed.is(ModBlocks.FLESH_VEINS.get()) || !MultifaceBlock.hasFace(placed, face)) return false;
        Source origin = captureSource(level, source, null); if (origin == null || !supported(level, target, face)) return false;
        UUID hive = origin.hive();
        Support support = captureSupport(level, target, face, hive);
        if (support == null) return false;
        UUID tx = UUID.randomUUID();
        if (source.equals(target) || source.equals(target.relative(face))) return false;
        var plan = HiveSpendJournal.Plan.veinWithSource(tx, hive, face, target.asLong(), source.asLong(), origin.instance());
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive) || data.hasPendingVeinGrowth(hive)
                    || !empty(level, target, data) || !sameSupport(level, target, face, support, hive, null)
                    || !sameSource(level, source, origin, null) || !validSite.getAsBoolean()
                    || !data.mayPrepareSpend(plan)) return false;
            var prepared = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=vein_prepare source={} target={} hive={} tx={} cost={} result={}", source, target, hive, tx, plan.cost(), prepared);
            if (prepared != HiveSpendJournal.Result.APPLIED) return false;
            if (data.isWriteFailed() || data.hasPendingPromotion(hive) || !sameSource(level, source, origin, tx)
                    || !empty(level, target, data) || !sameSupport(level, target, face, support, hive, tx) || !validSite.getAsBoolean()) {
                settle(data, tx, false); return false;
            }
            // Neighbor callbacks and lineage pulses may run synchronously; no refund beyond here.
            if (!level.setBlockAndUpdate(target, placed)) return uncertain(source, target, hive, tx, "set_failed");
            if (!intact(level, target, face, null, null) || !sameSupport(level, target, face, support, hive, tx) || !sameSource(level, source, origin, tx)
                    || data.isWriteFailed() || data.hasPendingPromotion(hive) || data.block(target.asLong()) != null)
                return uncertain(source, target, hive, tx, "world_changed");
            var vein = (FleshVeinsBlockEntity)level.getBlockEntity(target);
            if (!vein.economicIdentityValid() || vein.economicHiveId() != null || !vein.bindEconomicIdentity(hive, tx))
                return uncertain(source, target, hive, tx, "identity");
            VeinTierEngine.onChildGrown(level, source, target);
            if (!intact(level, target, face, hive, tx) || !sameSupport(level, target, face, support, hive, tx) || !sameSource(level, source, origin, tx)
                    || data.isWriteFailed() || data.hasPendingPromotion(hive) || data.block(target.asLong()) != null)
                return uncertain(source, target, hive, tx, "pulse_changed_world");
            settle(data, tx, true);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=vein_settle source={} target={} support={} hive={} tx={} buffer_support={} world_save_atomic=false", source, target, target.relative(face), hive, tx, support.buffer());
            return true;
        } catch (IOException | RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=vein_error source={} target={} hive={} tx={} reason={} outcome_unknown=true", source, target, hive, tx, failure.toString());
            return false;
        }
    }
    private static boolean intact(ServerLevel level, BlockPos target, Direction face, UUID hive, UUID tx) {
        if (!loaded(level, target) || !supported(level, target, face) || !level.getBlockState(target).is(ModBlocks.FLESH_VEINS.get())
                || !MultifaceBlock.hasFace(level.getBlockState(target), face)
                || !(level.getBlockEntity(target) instanceof FleshVeinsBlockEntity vein) || vein.isRemoved()) return false;
        return hive == null || vein.economicIdentityValid() && hive.equals(vein.economicHiveId()) && tx.equals(vein.economicInstanceId());
    }
    private static void settle(HiveEconomyData data, UUID tx, boolean success) {
        var r = data.settleSpend(tx, success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (r != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle vein " + tx);
        data.flushDurably();
    }
    private static boolean uncertain(BlockPos source, BlockPos target, UUID hive, UUID tx, String reason) {
        CarnisMod.LOGGER.info("[CarnisEconomy] event=vein_uncertain source={} target={} hive={} tx={} reason={} held=true world_save_atomic=false", source, target, hive, tx, reason);
        return false;
    }
}
