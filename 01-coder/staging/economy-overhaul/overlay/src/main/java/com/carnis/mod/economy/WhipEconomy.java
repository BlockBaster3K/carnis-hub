package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.ThornWhipBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;
import java.util.UUID;

/** Paid two-block whip. Journal and chunk saves are separate, not a crash-atomic transaction. */
public final class WhipEconomy {
    public static final class Ticket {
        private final HiveEconomyData data; private final ServerLevel level; private final LivingEntity builder;
        private final UUID hive, tx, instance; private final long support; private final FleshSupportEconomy.Snapshot flesh; private final VerticalBuildFence.Session construction; private boolean started;
        private Ticket(HiveEconomyData data, ServerLevel level, LivingEntity builder, UUID hive, UUID tx, UUID instance, long support, FleshSupportEconomy.Snapshot flesh, VerticalBuildFence.Session construction) {
            this.data = data; this.level = level; this.builder = builder; this.hive = hive; this.tx = tx; this.instance = instance; this.support = support; this.flesh = flesh; this.construction = construction;
        }
        public UUID tx() { return tx; } public UUID hive() { return hive; }
    }
    private WhipEconomy() { }
    private static boolean loaded(ServerLevel level, BlockPos pos) {
        return level.isInWorldBounds(pos) && level.hasChunkAt(pos);
    }
    private static boolean siteClear(ServerLevel level, BlockPos support, HiveEconomyData data) {
        // Living flesh is a BaseEntityBlock in 4.11 (its BE renders the transition).
        // We do not overwrite it, but require that its loaded entity is intact.
        if (!loaded(level, support) || !level.getBlockState(support).is(ModBlocks.LIVING_FLESH.get())
                || !(level.getBlockEntity(support) instanceof com.carnis.mod.block.entity.FleshTransitionBlockEntity flesh)
                || flesh.isRemoved() || data.block(support.asLong()) != null) return false;
        for (int dy = 1; dy <= 2; dy++) {
            BlockPos p = support.offset(0, dy, 0);
            if (!loaded(level, p) || !level.getBlockState(p).isAir() || level.getBlockEntity(p) != null
                    || data.block(p.asLong()) != null) return false;
        }
        return true;
    }
    private static boolean complete(ServerLevel level, BlockPos support) {
        if (!loaded(level, support) || !level.getBlockState(support).is(ModBlocks.LIVING_FLESH.get())
                || !(level.getBlockEntity(support) instanceof com.carnis.mod.block.entity.FleshTransitionBlockEntity flesh)
                || flesh.isRemoved()) return false;
        for (int dy = 1; dy <= 2; dy++) {
            BlockPos pos = support.offset(0, dy, 0);
            if (!loaded(level, pos) || !level.getBlockState(pos).is(dy == 1 ? ModBlocks.THORN_WHIP.get() : ModBlocks.THORN_WHIP_TIP.get())) return false;
        }
        return true;
    }
    /** A confirmed support must belong to this builder; ordinary unbound legacy flesh is still usable. */
    public static boolean mayBuild(ServerLevel level, BlockPos support, LivingEntity builder) {
        if (support == null || builder == null || !builder.isAlive() || builder.isRemoved()) return false;
        UUID hive = HiveFocusGame.memberHive(level, builder); if (hive == null) return false;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            return !data.isWriteFailed() && !data.hasPendingPromotion(hive)
                    && !data.hasPendingSpend(hive, HiveSpendJournal.Action.BUILD_WHIP)
                    && data.available(hive) >= 50 && data.available(hive) - 50 >= data.reserve(hive)
                    && data.mayPrepareSpend(hive, HiveSpendJournal.Action.BUILD_WHIP, support.asLong(), UUID.randomUUID())
                    && siteClear(level, support, data) && FleshSupportEconomy.capture(level, support, hive, null) != null
                    && VerticalBuildFence.capture(level,data,support,hive,HiveSpendJournal.Action.BUILD_WHIP) != null;
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    public static Ticket begin(ServerLevel level, BlockPos support, LivingEntity builder) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (!mayBuild(level, support, builder)) return null;
        UUID hive = HiveFocusGame.memberHive(level, builder);
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (hive == null || data.hasPendingSpend(hive, HiveSpendJournal.Action.BUILD_WHIP)) return null;
            var flesh = FleshSupportEconomy.capture(level, support, hive, null);
            if (flesh == null) return null;
            var construction=VerticalBuildFence.capture(level,data,support,hive,HiveSpendJournal.Action.BUILD_WHIP);
            if (construction == null) return null;
            UUID tx = UUID.randomUUID(), instance = UUID.randomUUID();
            var plan = HiveSpendJournal.Plan.initialPriceAt(tx, hive, HiveSpendJournal.Action.BUILD_WHIP, support.asLong(), instance);
            var result = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=whip_prepare support={} hive={} instance={} tx={} amount={} result={}", support, hive, instance, tx, plan.cost(), result);
            return result == HiveSpendJournal.Result.APPLIED ? new Ticket(data, level, builder, hive, tx, instance, support.asLong(), flesh, construction) : null;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=whip_prepare_error support={} reason={} action_started=false", support, failure.toString()); return null;
        }
    }
    private static boolean matches(ServerLevel level, BlockPos support, Ticket ticket) {
        if (ticket == null || ticket.level != level || ticket.support != support.asLong()) return false;
        var e = ticket.data.spend(ticket.tx); if (e == null || e.state() != HiveSpendJournal.State.HELD) return false;
        var p = e.plan(); return p.action() == HiveSpendJournal.Action.BUILD_WHIP && p.cost() == 50
                && p.targetPosition() != null && p.targetPosition().longValue() == ticket.support
                && ticket.hive.equals(p.hive()) && ticket.instance.equals(p.targetInstance());
    }
    /** Must be called immediately before the first world mutation. */
    public static boolean start(ServerLevel level, BlockPos support, LivingEntity builder, Ticket ticket) {
        if (!matches(level, support, ticket) || ticket.started || ticket.builder != builder
                || !ticket.hive.equals(HiveFocusGame.memberHive(level, builder))
                || ticket.data.isWriteFailed() || ticket.data.hasPendingPromotion(ticket.hive)
                || !siteClear(level, support, ticket.data) || !VerticalBuildFence.initial(ticket.construction,ticket.tx)
                || !FleshSupportEconomy.same(level, ticket.flesh, ticket.hive, ticket.tx)) return false;
        ticket.started = true; return true;
    }
    /** Only possible before start(); rollback of callbacks is not evidence of no effects. */
    public static boolean cancelBeforeStart(ServerLevel level, BlockPos support, Ticket ticket) {
        if (!matches(level, support, ticket) || ticket.started) return false;
        settle(ticket, false); return true;
    }
    private static boolean active(ServerLevel level, BlockPos support, LivingEntity builder, Ticket ticket) {
        return matches(level,support,ticket) && ticket.started && ticket.builder == builder && builder != null
                && builder.isAlive() && !builder.isRemoved() && ticket.hive.equals(HiveFocusGame.memberHive(level,builder))
                && !ticket.data.isWriteFailed() && !ticket.data.hasPendingPromotion(ticket.hive)
                && FleshSupportEconomy.same(level,ticket.flesh,ticket.hive,ticket.tx);
    }
    public static boolean canPlacePart(ServerLevel level, BlockPos support, LivingEntity builder, Ticket ticket, int part) {
        return active(level,support,builder,ticket) && VerticalBuildFence.canPlace(ticket.construction,ticket.tx,part);
    }
    public static boolean acceptPart(ServerLevel level, BlockPos support, LivingEntity builder, Ticket ticket, int part) {
        return active(level,support,builder,ticket) && VerticalBuildFence.accept(ticket.construction,ticket.tx,part);
    }
    public static boolean bindBuilt(ServerLevel level, BlockPos support, LivingEntity builder, Ticket ticket) {
        if (!active(level,support,builder,ticket) || !complete(level,support)
                || !VerticalBuildFence.complete(ticket.construction,ticket.tx,false,null)) return false;
        BlockPos base = support.offset(0, 1, 0);
        if (!(level.getBlockEntity(base) instanceof ThornWhipBlockEntity whip) || whip != VerticalBuildFence.organ(ticket.construction) || whip.isRemoved() || !whip.economicIdentityValid()) return false;
        var old = ticket.data.block(base.asLong());
        if (old != null) return old.kind() == HiveOwnership.BlockKind.WHIP && old.hive().equals(ticket.hive)
                && old.instance().equals(ticket.instance) && ticket.hive.equals(whip.economicHiveId()) && ticket.instance.equals(whip.economicInstanceId());
        if (whip.economicHiveId() != null || !ticket.data.bindBlock(base.asLong(), ticket.instance, ticket.hive, HiveOwnership.BlockKind.WHIP)) return false;
        boolean ok = whip.bindEconomicIdentity(ticket.hive, ticket.instance);
        if (!ok && !ticket.data.removeBlock(base.asLong(), ticket.instance)) throw new IllegalStateException("cannot undo failed whip index");
        CarnisMod.LOGGER.info("[CarnisEconomy] event=whip_bind pos={} hive={} instance={} tx={} success={}", base, ticket.hive, ticket.instance, ticket.tx, ok);
        return ok;
    }
    public static HiveOwnership.BlockBinding binding(ServerLevel level, BlockPos base) {
        if (!complete(level, base.offset(0, -1, 0)) || !(level.getBlockEntity(base) instanceof ThornWhipBlockEntity whip)
                || whip.isRemoved() || !whip.economicIdentityValid()) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level); if (data.isWriteFailed()) return null;
            var b = data.block(base.asLong());
            return b != null && b.kind() == HiveOwnership.BlockKind.WHIP && !data.hasPendingPromotion(b.hive())
                    && b.hive().equals(whip.economicHiveId()) && b.instance().equals(whip.economicInstanceId()) ? b : null;
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    public static boolean finish(ServerLevel level, BlockPos support, LivingEntity builder, Ticket ticket) {
        if (!active(level,support,builder,ticket)
                || !VerticalBuildFence.complete(ticket.construction,ticket.tx,true,ticket.instance)) return false;
        var b = binding(level, support.offset(0, 1, 0));
        if (b == null || !ticket.hive.equals(b.hive()) || !ticket.instance.equals(b.instance())) return false;
        settle(ticket, true); return true;
    }
    private static void settle(Ticket ticket, boolean success) {
        var result = ticket.data.settleSpend(ticket.tx, success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle whip " + ticket.tx);
        ticket.data.flushDurably();
        CarnisMod.LOGGER.info("[CarnisEconomy] event=whip_settle support={} hive={} tx={} success={} world_save_atomic=false",
                BlockPos.of(ticket.support), ticket.hive, ticket.tx, success);
    }
    /** Called on base removal before multipart callbacks, even if the shape is damaged. */
    public static void removed(ServerLevel level, BlockPos base) {
        if (!(level.getBlockEntity(base) instanceof ThornWhipBlockEntity whip) || !whip.economicIdentityValid()
                || whip.economicHiveId() == null || whip.economicInstanceId() == null) return;
        try {
            var data = HiveEconomyStore.attachExisting(level); var b = data.block(base.asLong());
            boolean match = b != null && b.kind() == HiveOwnership.BlockKind.WHIP
                    && b.hive().equals(whip.economicHiveId()) && b.instance().equals(whip.economicInstanceId());
            boolean ok = match && data.removeBlock(base.asLong(), whip.economicInstanceId());
            CarnisMod.LOGGER.info("[CarnisEconomy] event=whip_removed pos={} hive={} instance={} registry_removed={}", base, whip.economicHiveId(), whip.economicInstanceId(), ok);
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=whip_remove_error pos={} reason={}", base, failure.toString());
        }
    }
}
