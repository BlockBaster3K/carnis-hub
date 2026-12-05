package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** Physical identity and paid actions of eyes; never guess ownership by distance. */
public final class EyeEconomy {
    private EyeEconomy() { }
    private static EconomicEye node(ServerLevel level, BlockPos pos) {
        if (!level.hasChunkAt(pos)) return null;
        var state = level.getBlockState(pos);
        if (!state.is(ModBlocks.HIVE_EYE.get()) && !state.is(ModBlocks.ALL_SEEING_EYE.get())) return null;
        if (!(level.getBlockEntity(pos) instanceof EconomicEye eye) || eye.economicEyeRemoved() || !eye.economicIdentityValid()) return null;
        return eye;
    }
    public static HiveOwnership.BlockBinding binding(ServerLevel level, BlockPos pos) {
        var eye = node(level, pos);
        if (eye == null) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed()) return null;
            var b = data.block(pos.asLong());
            return b != null && b.kind() == HiveOwnership.BlockKind.EYE && !data.hasPendingPromotion(b.hive())
                    && b.hive().equals(eye.economicHiveId()) && b.instance().equals(eye.economicInstanceId()) ? b : null;
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    private static boolean bind(ServerLevel level, BlockPos pos, UUID hive, String source, UUID plannedInstance) {
        var eye = node(level, pos);
        if (eye == null) return false;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive)) return false;
            var old = data.block(pos.asLong());
            if (old != null) return old.kind() == HiveOwnership.BlockKind.EYE && old.hive().equals(hive)
                    && hive.equals(eye.economicHiveId()) && old.instance().equals(eye.economicInstanceId())
                    && (plannedInstance == null || plannedInstance.equals(old.instance()));
            if (eye.economicHiveId() != null) return false;
            UUID instance = plannedInstance == null ? UUID.randomUUID() : plannedInstance;
            if (!data.bindBlock(pos.asLong(), instance, hive, HiveOwnership.BlockKind.EYE)) return false;
            boolean ok = eye.bindEconomicIdentity(hive, instance);
            if (!ok && !data.removeBlock(pos.asLong(), instance)) throw new IllegalStateException("cannot undo eye index");
            CarnisMod.LOGGER.info("[CarnisEconomy] event=eye_bind pos={} hive={} instance={} source={} success={}", pos, hive, instance, source, ok);
            return ok;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=eye_bind_error pos={} hive={} reason={}", pos, hive, failure.toString()); return false;
        }
    }
    public static boolean bindFromHeart(ServerLevel level, BlockPos pos, PulsingHeartBlockEntity heart, UUID plannedInstance) {
        if (plannedInstance == null || heart.economicHiveId() == null || HiveHeartExperiment.checked(level, heart) == null) return false;
        return bind(level, pos, heart.economicHiveId(), "heart:" + heart.getBlockPos(), plannedInstance);
    }
    public static boolean bindFromMember(ServerLevel level, BlockPos pos, LivingEntity builder) {
        UUID hive = HiveFocusGame.memberHive(level, builder);
        return hive != null && bind(level, pos, hive, builder.getUUID().toString(), null);
    }
    public static void removed(ServerLevel level, BlockPos pos) {
        // Read the old BE directly: the block state may already be replaced in onRemove.
        if (!(level.getBlockEntity(pos) instanceof EconomicEye eye) || !eye.economicIdentityValid()
                || eye.economicHiveId() == null || eye.economicInstanceId() == null) return;
        try {
            var data = HiveEconomyStore.attachExisting(level); var b = data.block(pos.asLong());
            boolean match = b != null && b.kind() == HiveOwnership.BlockKind.EYE
                    && b.hive().equals(eye.economicHiveId()) && b.instance().equals(eye.economicInstanceId());
            boolean removed = match && data.removeBlock(pos.asLong(), eye.economicInstanceId());
            CarnisMod.LOGGER.info("[CarnisEconomy] event=eye_removed pos={} hive={} instance={} registry_removed={}", pos, eye.economicHiveId(), eye.economicInstanceId(), removed);
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=eye_remove_error pos={} reason={}", pos, failure.toString());
        }
    }
    public static boolean mayUpgrade(ServerLevel level, BlockPos pos, LivingEntity member) {
        if (!level.hasChunkAt(pos) || !level.getBlockState(pos).is(ModBlocks.HIVE_EYE.get())) return false;
        UUID hive = HiveFocusGame.memberHive(level, member); var b = binding(level, pos);
        if (hive == null || b == null || !hive.equals(b.hive())) return false;
        try { return HiveEconomyStore.attachExisting(level).mayPrepareSpend(hive, HiveSpendJournal.Action.UPGRADE_ORGAN, pos.asLong(), b.instance()); }
        catch (IOException | IllegalStateException failure) { return false; }
    }
    public record UpgradeTicket(HiveEconomyData data, UUID hive, UUID oldInstance, UUID tx) { }
    public static UpgradeTicket beginUpgrade(ServerLevel level, BlockPos pos, LivingEntity member) {
        if (!mayUpgrade(level, pos, member)) return null;
        var eye = binding(level, pos); if (eye == null) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level); UUID tx = UUID.randomUUID();
            var plan = HiveSpendJournal.Plan.initialPriceAt(tx, eye.hive(), HiveSpendJournal.Action.UPGRADE_ORGAN, pos.asLong(), eye.instance());
            var result = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=eye_upgrade_prepare pos={} hive={} instance={} tx={} amount={} result={} available={} reserve={}",
                    pos, eye.hive(), eye.instance(), tx, plan.cost(), result, data.available(eye.hive()), data.reserve(eye.hive()));
            return result == HiveSpendJournal.Result.APPLIED ? new UpgradeTicket(data, eye.hive(), eye.instance(), tx) : null;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=eye_upgrade_prepare_error pos={} reason={}", pos, failure.toString()); return null;
        }
    }
    public static boolean settleUpgrade(ServerLevel level, BlockPos pos, UpgradeTicket ticket, boolean success) {
        var b = binding(level, pos);
        boolean match = b != null && ticket.hive().equals(b.hive()) && (success != ticket.oldInstance().equals(b.instance()));
        match = match && level.getBlockState(pos).is(success ? ModBlocks.ALL_SEEING_EYE.get() : ModBlocks.HIVE_EYE.get());
        if (!match) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=eye_upgrade_uncertain pos={} hive={} tx={} held=true", pos, ticket.hive(), ticket.tx()); return false;
        }
        var result = ticket.data().settleSpend(ticket.tx(), success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle eye upgrade " + ticket.tx());
        ticket.data().flushDurably();
        CarnisMod.LOGGER.info("[CarnisEconomy] event=eye_upgrade_settle pos={} hive={} tx={} success={} available={} world_save_atomic=false",
                pos, ticket.hive(), ticket.tx(), success, ticket.data().available(ticket.hive()));
        return true;
    }
    /** SKIPPED means insertion never started. UNCERTAIN must not be discarded or retried by the caller. */
    public enum ReinforcementResult { SPAWNED, SKIPPED, UNCERTAIN }
    /** One attempt, one paid spawn; post-insertion ambiguity retains the journal entry. */
    public static ReinforcementResult reinforce(ServerLevel level, BlockPos pos, LivingEntity child, HiveSpendJournal.Action action) {
        if (action != HiveSpendJournal.Action.REINFORCEMENT_LIGHT && action != HiveSpendJournal.Action.REINFORCEMENT_HEAVY
                && action != HiveSpendJournal.Action.AMALGAM) throw new IllegalArgumentException("invalid reinforcement price");
        var eye = binding(level, pos);
        if (eye == null) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_uncertain pos={} child={} reason=eye_unavailable no_hold_created=true", pos, child.getUUID());
            return ReinforcementResult.UNCERTAIN;
        }
        return reinforce(level, pos, child, action, eye.hive(), eye.instance());
    }
    /** Caller pins a verified physical eye, so callbacks cannot redirect its charge to a replacement. */
    public static ReinforcementResult reinforce(ServerLevel level, BlockPos pos, LivingEntity child, HiveSpendJournal.Action action,
                                    UUID expectedHive, UUID expectedInstance) {
        return reinforce(level, pos, child, action, expectedHive, expectedInstance, () -> true);
    }
    /** The source and route must still be valid across preparation and entity binding. */
    public static ReinforcementResult reinforce(ServerLevel level, BlockPos pos, LivingEntity child, HiveSpendJournal.Action action,
                                    UUID expectedHive, UUID expectedInstance, BooleanSupplier sourceValid) {
        if (action != HiveSpendJournal.Action.REINFORCEMENT_LIGHT && action != HiveSpendJournal.Action.REINFORCEMENT_HEAVY
                && action != HiveSpendJournal.Action.AMALGAM) throw new IllegalArgumentException("invalid reinforcement price");
        var eye = binding(level, pos); if (eye == null || !eye.hive().equals(expectedHive) || !eye.instance().equals(expectedInstance)) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_uncertain pos={} child={} reason=unowned_replaced_or_unavailable no_hold_created=true", pos, child.getUUID()); return ReinforcementResult.UNCERTAIN;
        }
        try {
            var data = HiveEconomyStore.attachExisting(level); UUID tx = UUID.randomUUID();
            UUID childId = child.getUUID();
            if (!freshChild(level, data, child, childId)) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_uncertain pos={} child={} tx={} reason=child_not_fresh", pos, childId, tx);
                return ReinforcementResult.UNCERTAIN;
            }
            boolean sourceInitiallyValid = sourceValid.getAsBoolean();
            if (!freshChild(level, data, child, childId)) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_uncertain pos={} child={} tx={} reason=child_changed_before_prepare", pos, childId, tx);
                return ReinforcementResult.UNCERTAIN;
            }
            if (!sourceInitiallyValid || !eye.equals(binding(level, pos))) return ReinforcementResult.SKIPPED;
            var plan = HiveSpendJournal.Plan.initialPriceAt(tx, eye.hive(), action, pos.asLong(), childId);
            final HiveSpendJournal.Result result;
            try { result = data.prepareSpendDurably(plan); }
            catch (IllegalStateException failure) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_prepare_error pos={} hive={} child={} tx={} reason={} spawn_started=false",
                        pos, eye.hive(), child.getUUID(), tx, failure.toString());
                return ReinforcementResult.SKIPPED;
            }
            CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_prepare pos={} hive={} child={} tx={} action={} amount={} result={} available={} reserve={}",
                    pos, eye.hive(), child.getUUID(), tx, action, plan.cost(), result, data.available(eye.hive()), data.reserve(eye.hive()));
            if (result != HiveSpendJournal.Result.APPLIED) return ReinforcementResult.SKIPPED;
            boolean sourceStillValid = sourceValid.getAsBoolean();
            var afterPrepare = binding(level, pos);
            if (!freshChild(level, data, child, childId)) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_uncertain pos={} child={} tx={} reason=child_changed_before_bind held=true", pos, childId, tx);
                return ReinforcementResult.UNCERTAIN;
            }
            if (afterPrepare == null || !eye.equals(afterPrepare) || !sourceStillValid) {
                settleReinforcement(data, tx, false); return ReinforcementResult.SKIPPED; // No spawn or entity binding started.
            }
            boolean bound = HiveFocusGame.bindProduced(level, eye.hive(), child);
            if (!bound) {
                // The helper may fail after writing an index entry. Never refund
                // until any entry for this never-inserted child is gone.
                var registered = data.entity(child.getUUID());
                if (registered != null && (!eye.hive().equals(registered.hive())
                        || !HiveFocusGame.forgetUnspawned(level, eye.hive(), child))) {
                    CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_bind_uncertain pos={} child={} tx={} held=true", pos, child.getUUID(), tx);
                    return ReinforcementResult.UNCERTAIN;
                }
                settleReinforcement(data, tx, false); return ReinforcementResult.SKIPPED;
            }
            // Persist the child's index before insertion, not just the pre-bind hold.
            // If this write is ambiguous, insertion has not started but neither the
            // binding nor the journal can safely be undone by this attempt.
            try { data.flushDurably(); }
            catch (RuntimeException failure) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_bind_flush_uncertain pos={} hive={} child={} tx={} reason={}", pos, eye.hive(), child.getUUID(), tx, failure.toString());
                return ReinforcementResult.UNCERTAIN;
            }
            sourceStillValid = sourceValid.getAsBoolean();
            var afterBind = binding(level, pos);
            if (!childId.equals(child.getUUID()) || !child.isAlive() || child.isRemoved()
                    || level.getEntity(childId) != null || !eye.hive().equals(HiveFocusGame.memberHive(level, child))) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_uncertain pos={} child={} tx={} reason=child_changed_before_insert held=true", pos, childId, tx);
                return ReinforcementResult.UNCERTAIN;
            }
            if (!sourceStillValid || !eye.equals(afterBind)) {
                if (!HiveFocusGame.forgetUnspawned(level, eye.hive(), child)) {
                    CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_unbind_uncertain pos={} child={} tx={} held=true", pos, child.getUUID(), tx);
                    return ReinforcementResult.UNCERTAIN;
                }
                settleReinforcement(data, tx, false); return ReinforcementResult.SKIPPED; // Insertion has not started.
            }
            // A false return or exception is not proof that callbacks had no effect.
            // Keep the child binding and the durable hold; never undo or retry here.
            try {
                if (!level.addFreshEntity(child)) {
                    CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_uncertain pos={} hive={} child={} tx={} reason=insert_false held=true", pos, eye.hive(), child.getUUID(), tx);
                    return ReinforcementResult.UNCERTAIN;
                }
                if (!childId.equals(child.getUUID()) || level.getEntity(childId) != child || child.isRemoved() || !child.isAlive()
                        || !eye.hive().equals(HiveFocusGame.memberHive(level, child))) {
                    CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_uncertain pos={} hive={} child={} tx={} reason=child_mismatch held=true", pos, eye.hive(), child.getUUID(), tx);
                    return ReinforcementResult.UNCERTAIN;
                }
                settleReinforcement(data, tx, true);
                return ReinforcementResult.SPAWNED;
            } catch (RuntimeException failure) {
                // Settlement may have reached disk before failing; do not claim the hold is
                // definitely still HELD. The stored journal requires inspection either way.
                CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_exception pos={} hive={} child={} tx={} reason={} outcome=uncertain", pos, eye.hive(), child.getUUID(), tx, failure.toString());
                return ReinforcementResult.UNCERTAIN;
            }
        } catch (IOException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_error pos={} reason={}", pos, failure.toString()); return ReinforcementResult.UNCERTAIN;
        }
    }
    private static boolean freshChild(ServerLevel level, HiveEconomyData data, LivingEntity child, UUID id) {
        if (!id.equals(child.getUUID()) || !child.isAlive() || child.isRemoved()
                || level.getEntity(id) != null || data.entity(id) != null) return false;
        var identity = HiveNodeIdentity.readEntity(child.getPersistentData(), id);
        return identity.isValid() && !identity.isBound();
    }
    private static void settleReinforcement(HiveEconomyData data, UUID tx, boolean success) {
        var result = data.settleSpend(tx, success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle reinforcement " + tx);
        data.flushDurably();
        CarnisMod.LOGGER.info("[CarnisEconomy] event=reinforcement_settle tx={} success={} world_save_atomic=false", tx, success);
    }
}
