package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.block.entity.FleshVeinsBlockEntity;
import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.MultifaceBlock;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** Paid buffer-to-flesh conversion for one verified vein and one buffer of the same hive. */
public final class ReinfectBufferEconomy {
    public enum FleshKind { LIVING, OSSIFIED, FIREPROOF }
    private ReinfectBufferEconomy() { }
    public static FleshKind kind(BlockState state) {
        if (state.is(ModBlocks.LIVING_FLESH.get())) return FleshKind.LIVING;
        if (state.is(ModBlocks.OSSIFIED_FLESH.get())) return FleshKind.OSSIFIED;
        if (state.is(ModBlocks.FIREPROOF_FLESH.get())) return FleshKind.FIREPROOF;
        return null;
    }
    public static UUID expectedInstance(UUID tx, FleshKind kind) {
        return UUID.nameUUIDFromBytes(("carnis:reinfected-flesh:" + tx + ":" + kind.name()).getBytes(StandardCharsets.UTF_8));
    }
    private static boolean loaded(ServerLevel level, BlockPos pos) { return pos != null && level.isInWorldBounds(pos) && level.hasChunkAt(pos); }
    public static boolean onlyFace(BlockState state, Direction face) {
        if (!state.is(ModBlocks.FLESH_VEINS.get()) || !MultifaceBlock.hasFace(state, face)) return false;
        for (Direction other : Direction.values()) if (other != face && MultifaceBlock.hasFace(state, other)) return false;
        return true;
    }
    private static boolean sourceBefore(ServerLevel level, BlockPos pos, Direction face, FleshVeinsBlockEntity source, UUID hive, UUID tx) {
        return loaded(level, pos) && level.getBlockEntity(pos) == source && !source.isRemoved()
                && onlyFace(level.getBlockState(pos), face)
                && com.carnis.mod.block.FleshVeinsBlock.tierOf(level.getBlockState(pos)) == com.carnis.mod.block.FleshVeinsBlock.MAX_TIER
                && hive.equals(VeinGrowthEconomy.ownerForSpend(level, pos, tx));
    }
    private static boolean targetBefore(ServerLevel level, BlockPos pos, BlockState old, HiveStructureBlockEntity buffer, UUID hive, UUID tx) {
        return loaded(level, pos) && old.equals(level.getBlockState(pos)) && level.getBlockEntity(pos) == buffer && !buffer.isRemoved()
                && hive.equals(TissueBufferEconomy.ownerForSpend(level, pos, tx));
    }
    /** Conversion may legitimately remove the last face of the source vein. */
    private static boolean sourceAfter(ServerLevel level, BlockPos pos) {
        if (!loaded(level, pos)) return false;
        var state = level.getBlockState(pos); Object be = level.getBlockEntity(pos);
        return state.isAir() && be == null;
    }
    /** Caller checks timer, heart/shock gates and adaptation mapping; toHost points from vein to buffer. */
    public static boolean convert(ServerLevel level, BlockPos sourcePos, Direction toHost, BlockState expected,
                                  BlockState replacement, BooleanSupplier validSite) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (!loaded(level, sourcePos) || toHost == null || expected == null || replacement == null || validSite == null
                || !(level.getBlockEntity(sourcePos) instanceof FleshVeinsBlockEntity source)) return false;
        BlockPos target = sourcePos.relative(toHost);
        if (!loaded(level, target) || !(level.getBlockEntity(target) instanceof HiveStructureBlockEntity buffer)) return false;
        var oldKind = TissueBufferEconomy.kind(expected); var newKind = kind(replacement);
        if (newKind == null || !(oldKind == TissueBufferEconomy.Kind.SOIL || oldKind == TissueBufferEconomy.Kind.STONE
                || oldKind == TissueBufferEconomy.Kind.BONE) || oldKind == TissueBufferEconomy.Kind.BONE && newKind != FleshKind.OSSIFIED) return false;
        UUID hive = VeinGrowthEconomy.owner(level, sourcePos);
        if (hive == null || !hive.equals(TissueBufferEconomy.owner(level, target))) return false;
        UUID tx = UUID.randomUUID();
        try {
            var data = HiveEconomyStore.attachExisting(level); var action = HiveSpendJournal.reinfectAction(toHost.getOpposite());
            UUID instance = expectedInstance(tx, newKind);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive) || data.hasPendingReinfection(hive)
                    || !sourceBefore(level, sourcePos, toHost, source, hive, null) || !targetBefore(level, target, expected, buffer, hive, null)
                    || !validSite.getAsBoolean() || !data.mayPrepareSpend(hive, action, target.asLong(), instance)
                    || !OrganGrowthBudget.allows(level,data,hive,action.price())) return false;
            var plan = HiveSpendJournal.Plan.initialPriceAt(tx, hive, action, target.asLong(), instance);
            var prepared = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=reinfect_prepare source={} target={} hive={} tx={} kind={} cost={} result={}", sourcePos, target, hive, tx, newKind, plan.cost(), prepared);
            if (prepared != HiveSpendJournal.Result.APPLIED) return false;
            if (data.isWriteFailed() || data.hasPendingPromotion(hive) || !sourceBefore(level, sourcePos, toHost, source, hive, tx)
                    || !targetBefore(level, target, expected, buffer, hive, tx) || !validSite.getAsBoolean()) {
                settle(data, tx, false); return false;
            }
            // VeinTierEngine recognizes a host becoming flesh and suppresses cut pulses.
            if (!level.setBlockAndUpdate(target, replacement)) return uncertain(sourcePos, target, hive, tx, "set_failed");
            if (!loaded(level, target) || kind(level.getBlockState(target)) != newKind
                    || !(level.getBlockEntity(target) instanceof FleshTransitionBlockEntity flesh) || flesh.isRemoved()
                    || !flesh.economicIdentityValid() || flesh.economicHiveId() != null || data.block(target.asLong()) != null
                    || !sourceAfter(level, sourcePos) || data.isWriteFailed() || data.hasPendingPromotion(hive))
                return uncertain(sourcePos, target, hive, tx, "world_changed");
            if (!flesh.bindEconomicIdentity(hive, tx)) return uncertain(sourcePos, target, hive, tx, "identity");
            settle(data, tx, true);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=reinfect_settle source={} target={} hive={} tx={} world_save_atomic=false", sourcePos, target, hive, tx);
            return true;
        } catch (IOException | RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=reinfect_error source={} target={} hive={} tx={} reason={} outcome_unknown=true", sourcePos, target, hive, tx, failure.toString());
            return false;
        }
    }
    private static void settle(HiveEconomyData data, UUID tx, boolean success) {
        var r = data.settleSpend(tx, success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (r != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle reinfection " + tx);
        data.flushDurably();
    }
    private static boolean uncertain(BlockPos source, BlockPos target, UUID hive, UUID tx, String reason) {
        CarnisMod.LOGGER.info("[CarnisEconomy] event=reinfect_uncertain source={} target={} hive={} tx={} reason={} held=true world_save_atomic=false", source, target, hive, tx, reason);
        return false;
    }
}
