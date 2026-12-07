package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.util.UUID;

/** Persist the hold and the exact child UUID before a heart attempts a birth.
 * The callback must report REJECTED only when insertion did not happen and no
 * world mutation was attempted. A block rollback cannot undo arbitrary callbacks.
 * World saves are not atomic with the ledger. */
public final class HeartBirthEconomy {
    public enum Outcome { SPAWNED, REJECTED, UNCERTAIN }
    @FunctionalInterface public interface Attempt { Outcome run(); }
    private HeartBirthEconomy() { }
    public static Outcome spawn(ServerLevel level, PulsingHeartBlockEntity heart, BlockPos target,
                                LivingEntity child, HiveSpendJournal.Action action, long cost, Attempt attempt) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (action != HiveSpendJournal.Action.HEART_LARVA && action != HiveSpendJournal.Action.SENTINEL)
            throw new IllegalArgumentException("unsupported heart birth");
        if (action == HiveSpendJournal.Action.HEART_LARVA ? cost < 1 || cost > 1000 : cost != action.price()) return Outcome.REJECTED;
        if (attempt == null || child == null || !child.isAlive() || child.isRemoved()
                || !level.hasChunkAt(target) || level.isOutsideBuildHeight(target)) return Outcome.REJECTED;
        var data = HiveHeartExperiment.checked(level, heart);
        var identity = HiveNodeIdentity.readEntity(child.getPersistentData(), child.getUUID());
        if (data == null || !identity.isValid() || identity.isBound() || data.entity(child.getUUID()) != null
                || data.block(target.asLong()) != null) return Outcome.REJECTED;
        UUID hive = heart.economicHiveId();
        long available = data.available(hive);
        if (cost > available || action.priority() == TreasuryLedger.Priority.GROWTH
                && available - cost < data.reserve(hive)) return Outcome.REJECTED;
        UUID tx = UUID.randomUUID();
        // A previous birth could have inserted its child before an exception or crash.
        // Do not retry the same kind elsewhere in the hive until it is inspected.
        if (data.hasPendingSpend(hive, action)) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_birth_blocked hive={} action={} reason=pending_birth", hive, action);
            return Outcome.REJECTED;
        }
        var plan = new HiveSpendJournal.Plan(tx, hive, action, cost, target.asLong(), child.getUUID());
        try {
            var result = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_birth_prepare heart={} pos={} hive={} child={} tx={} action={} amount={} result={}",
                    heart.getBlockPos(), target, hive, child.getUUID(), tx, action, cost, result);
            if (result != HiveSpendJournal.Result.APPLIED) return Outcome.REJECTED;
        } catch (IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_birth_prepare_error pos={} hive={} child={} tx={} reason={} action_started=false",
                    target, hive, child.getUUID(), tx, failure.toString());
            return Outcome.REJECTED;
        }
        if (!HiveFocusGame.bindProduced(level, hive, child)) {
            // This helper may have left an index entry even though insertion did not start.
            var registered = data.entity(child.getUUID());
            if (registered != null && (!hive.equals(registered.hive()) || registered.kind() != HiveOwnership.EntityKind.MEMBER
                    || !HiveFocusGame.forgetUnspawned(level, hive, child))) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_birth_uncertain pos={} child={} tx={} reason=bind_cleanup held=true", target, child.getUUID(), tx);
                return Outcome.UNCERTAIN;
            }
            settle(data, tx, false); return Outcome.REJECTED;
        }
        final Outcome outcome;
        try { outcome = attempt.run(); }
        catch (RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_birth_exception pos={} child={} tx={} reason={} held=true", target, child.getUUID(), tx, failure.toString());
            throw failure;
        }
        if (outcome == Outcome.SPAWNED) {
            if (!hive.equals(HiveFocusGame.memberHive(level, child))) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_birth_uncertain pos={} child={} tx={} reason=member_mismatch held=true", target, child.getUUID(), tx);
                return Outcome.UNCERTAIN;
            }
            settle(data, tx, true); return Outcome.SPAWNED;
        }
        if (outcome != Outcome.REJECTED) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_birth_uncertain pos={} child={} tx={} reason=world_outcome held=true", target, child.getUUID(), tx);
            return Outcome.UNCERTAIN;
        }
        if (!HiveFocusGame.forgetUnspawned(level, hive, child)) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_birth_uncertain pos={} child={} tx={} reason=unbind held=true", target, child.getUUID(), tx);
            return Outcome.UNCERTAIN;
        }
        settle(data, tx, false); return Outcome.REJECTED;
    }
    private static void settle(HiveEconomyData data, UUID tx, boolean spawned) {
        var result = data.settleSpend(tx, spawned ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle heart birth " + tx);
        data.flushDurably();
        CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_birth_settle tx={} spawned={} world_save_atomic=false", tx, spawned);
    }
}
