package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import java.util.UUID;

/** Durable price and planned identity for an eye, pool or pillar placed by a heart.
 * Journal persistence is not atomic with chunk or block-entity persistence. */
public final class HeartOrganEconomy {
    public enum Kind { EYE, POOL, PILLAR }
    public static final class Ticket {
        private final HiveEconomyData data; private final UUID hive, instance, tx; private final long target; private final Kind kind;
        private final ServerLevel level; private final PulsingHeartBlockEntity heart; private final FleshSupportEconomy.Snapshot support;
        private boolean started;
        private Ticket(HiveEconomyData data, UUID hive, UUID instance, UUID tx, long target, Kind kind,
                       ServerLevel level, PulsingHeartBlockEntity heart, FleshSupportEconomy.Snapshot support) {
            this.data=data; this.hive=hive; this.instance=instance; this.tx=tx; this.target=target; this.kind=kind;
            this.level=level; this.heart=heart; this.support=support;
        }
        public HiveEconomyData data() { return data; } public UUID hive() { return hive; }
        public UUID instance() { return instance; } public UUID tx() { return tx; }
        public long target() { return target; } public Kind kind() { return kind; }
    }
    private HeartOrganEconomy() { }
    private static HiveSpendJournal.Action action(Kind kind) {
        return switch (kind) {
            case EYE -> HiveSpendJournal.Action.HEART_EYE_SUPPORTED;
            case POOL -> HiveSpendJournal.Action.HEART_POOL_SUPPORTED;
            case PILLAR -> HiveSpendJournal.Action.HEART_PILLAR_SUPPORTED;
        };
    }
    private static HiveSpendJournal.Action legacyAction(Kind kind) {
        return switch (kind) {
            case EYE -> HiveSpendJournal.Action.HEART_EYE;
            case POOL -> HiveSpendJournal.Action.HEART_POOL;
            case PILLAR -> HiveSpendJournal.Action.HEART_PILLAR;
        };
    }
    private static HiveEconomyData checkedHeart(ServerLevel level, PulsingHeartBlockEntity heart) {
        return heart != null && level.hasChunkAt(heart.getBlockPos()) && level.getBlockEntity(heart.getBlockPos()) == heart
                && !heart.isRemoved() ? HiveHeartExperiment.checked(level,heart) : null;
    }
    public static Ticket begin(ServerLevel level, PulsingHeartBlockEntity heart, BlockPos target, Kind kind) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (kind == null || !level.hasChunkAt(target) || level.isOutsideBuildHeight(target)
                || !level.getBlockState(target).isAir() || level.getBlockEntity(target) != null) return null;
        var data = checkedHeart(level, heart);
        if (data == null || data.block(target.asLong()) != null) return null;
        UUID hive = heart.economicHiveId();
        long available = data.available(hive), cost = action(kind).price();
        if (cost > available || available - cost < data.reserve(hive)) return null;
        UUID tx = UUID.randomUUID(), instance = UUID.randomUUID();
        if (data.hasPendingSpend(hive, action(kind)) || data.hasPendingSpend(hive, legacyAction(kind))) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_organ_blocked hive={} kind={} reason=pending_organ", hive, kind);
            return null;
        }
        var support=FleshSupportEconomy.capture(level,target.below(),hive,null);
        if (support == null) return null;
        var plan = HiveSpendJournal.Plan.initialPriceAt(tx, hive, action(kind), target.asLong(), instance);
        try {
            var result = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_organ_prepare kind={} heart={} pos={} hive={} instance={} tx={} amount={} result={}",
                    kind, heart.getBlockPos(), target, hive, instance, tx, plan.cost(), result);
            return result == HiveSpendJournal.Result.APPLIED ? new Ticket(data, hive, instance, tx, target.asLong(), kind, level, heart, support) : null;
        } catch (IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_organ_prepare_error kind={} pos={} hive={} tx={} reason={} world_changed=false",
                    kind, target, hive, tx, failure.toString());
            return null;
        }
    }
    /** Validate the reserved support immediately before the first placement attempt. */
    public static boolean start(ServerLevel level, PulsingHeartBlockEntity heart, BlockPos pos, Ticket ticket) {
        if (!matchesTicket(ticket,pos) || ticket.started || ticket.level != level || ticket.heart != heart
                || checkedHeart(level,heart) != ticket.data() || !ticket.hive.equals(heart.economicHiveId())
                || !level.hasChunkAt(pos) || level.isOutsideBuildHeight(pos) || !level.getBlockState(pos).isAir()
                || level.getBlockEntity(pos) != null || ticket.data.block(pos.asLong()) != null
                || !FleshSupportEconomy.same(level,ticket.support,ticket.hive,ticket.tx)) return false;
        ticket.started=true; return true;
    }
    /** Call only after placing the correct block by this heart, before settlement. */
    public static boolean bindPlaced(ServerLevel level, PulsingHeartBlockEntity heart, BlockPos pos, Ticket ticket) {
        if (!matchesTicket(ticket, pos) || !ticket.started || ticket.level != level || ticket.heart != heart
                || !ticket.hive().equals(heart.economicHiveId()) || checkedHeart(level, heart) != ticket.data()
                || !level.hasChunkAt(pos) || !FleshSupportEconomy.same(level,ticket.support,ticket.hive,ticket.tx)) return false;
        if (ticket.kind() == Kind.EYE) {
            return level.getBlockState(pos).is(ModBlocks.HIVE_EYE.get())
                    && EyeEconomy.bindFromHeart(level, pos, heart, ticket.instance());
        }
        if (ticket.kind() == Kind.POOL) return level.getBlockState(pos).is(ModBlocks.STOMACH_POOL.get())
                && BasinEconomy.registerFromHeart(level, pos, heart, ticket.instance());
        return level.getBlockState(pos).is(ModBlocks.NERVE_PILLAR.get())
                && PillarEconomy.bindFromHeart(level, pos, heart, ticket.instance());
    }
    private static boolean matchesTicket(Ticket ticket, BlockPos pos) {
        if (ticket == null || ticket.kind() == null || ticket.target() != pos.asLong()) return false;
        var entry = ticket.data().spend(ticket.tx());
        if (entry == null || entry.state() != HiveSpendJournal.State.HELD) return false;
        var p = entry.plan();
        return ticket.hive().equals(p.hive()) && ticket.instance().equals(p.targetInstance())
                && p.targetPosition() != null && p.targetPosition().longValue() == ticket.target()
                && p.action() == action(ticket.kind());
    }
    /** Rollback evidence is supplied by the same-tick block restorer, not by a reload.
     * Organ callbacks have side effects that block restoration alone cannot undo. */
    public static boolean settle(ServerLevel level, BlockPos pos, Ticket ticket, boolean success, boolean rollbackVerified) {
        return settle(level, pos, ticket, success, rollbackVerified, false);
    }
    /** noPlacementAttempted may only be true when capture failed before calling set. */
    public static boolean settle(ServerLevel level, BlockPos pos, Ticket ticket, boolean success,
                                 boolean rollbackVerified, boolean noPlacementAttempted) {
        if (!matchesTicket(ticket, pos) || ticket.level != level) return false;
        boolean proof = level.hasChunkAt(pos) && !level.isOutsideBuildHeight(pos);
        if (proof && success) {
            boolean block = switch (ticket.kind()) {
                case EYE -> level.getBlockState(pos).is(ModBlocks.HIVE_EYE.get());
                case POOL -> level.getBlockState(pos).is(ModBlocks.STOMACH_POOL.get());
                case PILLAR -> level.getBlockState(pos).is(ModBlocks.NERVE_PILLAR.get());
            };
            var entry = switch (ticket.kind()) {
                case EYE -> EyeEconomy.binding(level, pos);
                case POOL -> BasinEconomy.binding(level, pos);
                case PILLAR -> PillarEconomy.binding(level, pos);
            };
            proof = ticket.started && checkedHeart(level,ticket.heart) == ticket.data()
                    && FleshSupportEconomy.same(level,ticket.support,ticket.hive,ticket.tx)
                    && block && entry != null && ticket.hive().equals(entry.hive()) && ticket.instance().equals(entry.instance());
        } else if (proof) {
            proof = !ticket.started && rollbackVerified && noPlacementAttempted
                    && level.getBlockState(pos).isAir() && level.getBlockEntity(pos) == null
                    && ticket.data().block(pos.asLong()) == null;
        }
        if (!proof) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_organ_uncertain kind={} pos={} hive={} instance={} tx={} rollback={} no_placement_attempted={} held=true",
                    ticket.kind(), pos, ticket.hive(), ticket.instance(), ticket.tx(), rollbackVerified, noPlacementAttempted);
            return false;
        }
        var result = ticket.data().settleSpend(ticket.tx(), success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle heart organ " + ticket.tx());
        ticket.data().flushDurably();
        CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_organ_settle kind={} pos={} hive={} instance={} tx={} success={} world_save_atomic=false",
                ticket.kind(), pos, ticket.hive(), ticket.instance(), ticket.tx(), success);
        return true;
    }
}
