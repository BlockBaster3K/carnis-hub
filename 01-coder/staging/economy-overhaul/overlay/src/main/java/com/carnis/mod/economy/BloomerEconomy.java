package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.block.entity.SporeBloomerBlockEntity;
import com.carnis.mod.block.entity.SporeSproutBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;
import java.util.UUID;

/** Paid replacement of a sprout; snapshot and world files are not crash-atomic. */
public final class BloomerEconomy {
    public static final class Ticket {
        private final HiveEconomyData data; private final ServerLevel level; private final LivingEntity builder;
        private final UUID hive, tx, instance; private final long pos; private final FleshSupportEconomy.Snapshot flesh; private boolean started;
        private Ticket(HiveEconomyData data, ServerLevel level, LivingEntity builder, UUID hive, UUID tx, UUID instance, long pos, FleshSupportEconomy.Snapshot flesh) {
            this.data=data; this.level=level; this.builder=builder; this.hive=hive; this.tx=tx; this.instance=instance; this.pos=pos; this.flesh=flesh;
        }
        public UUID hive() { return hive; } public UUID tx() { return tx; }
    }
    private BloomerEconomy() { }
    private static boolean loaded(ServerLevel level, BlockPos pos) { return level.isInWorldBounds(pos) && level.hasChunkAt(pos); }
    private static boolean supportAndClearance(ServerLevel level, BlockPos pos, HiveEconomyData data) {
        BlockPos support=pos.offset(0,-1,0);
        if (!loaded(level,support) || !level.getBlockState(support).is(ModBlocks.LIVING_FLESH.get())
                || !(level.getBlockEntity(support) instanceof FleshTransitionBlockEntity flesh) || flesh.isRemoved()
                || data.block(support.asLong()) != null) return false;
        for (int dy=1;dy<=3;dy++) {
            BlockPos cell=pos.offset(0,dy,0);
            if (!loaded(level,cell)) return false;
            var state=level.getBlockState(cell);
            if ((!state.isAir() && !state.canBeReplaced()) || state.hasBlockEntity()
                    || level.getBlockEntity(cell) != null || data.block(cell.asLong()) != null) return false;
        }
        return true;
    }
    private static boolean siteClear(ServerLevel level, BlockPos pos, HiveEconomyData data) {
        return loaded(level,pos) && level.getBlockState(pos).is(ModBlocks.SPORE_SPROUT.get())
                && level.getBlockEntity(pos) instanceof SporeSproutBlockEntity sprout && !sprout.isRemoved()
                && data.block(pos.asLong()) == null && supportAndClearance(level,pos,data);
    }
    /** The sprout is unowned; a confirmed support must belong to this builder. */
    public static boolean mayBuild(ServerLevel level, BlockPos pos, LivingEntity builder) {
        if (pos == null || builder == null || !builder.isAlive() || builder.isRemoved()) return false;
        UUID hive=HiveFocusGame.memberHive(level,builder); if (hive == null) return false;
        try {
            var data=HiveEconomyStore.attachExisting(level);
            return !data.hasPendingSpend(hive,HiveSpendJournal.Action.BUILD_BLOOMER)
                    && data.mayPrepareSpend(hive,HiveSpendJournal.Action.BUILD_BLOOMER,pos.asLong(),UUID.randomUUID())
                    && siteClear(level,pos,data) && FleshSupportEconomy.capture(level,pos.offset(0,-1,0),hive,null) != null;
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    public static Ticket begin(ServerLevel level, BlockPos pos, LivingEntity builder) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (!mayBuild(level,pos,builder)) return null;
        UUID hive=HiveFocusGame.memberHive(level,builder);
        try {
            var data=HiveEconomyStore.attachExisting(level); UUID tx=UUID.randomUUID(), instance=UUID.randomUUID();
            if (hive == null || data.hasPendingSpend(hive,HiveSpendJournal.Action.BUILD_BLOOMER)) return null;
            var flesh=FleshSupportEconomy.capture(level,pos.offset(0,-1,0),hive,null); if (flesh == null) return null;
            var plan=HiveSpendJournal.Plan.initialPriceAt(tx,hive,HiveSpendJournal.Action.BUILD_BLOOMER,pos.asLong(),instance);
            var result=data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bloomer_prepare pos={} hive={} instance={} tx={} amount={} result={}",pos,hive,instance,tx,plan.cost(),result);
            return result == HiveSpendJournal.Result.APPLIED ? new Ticket(data,level,builder,hive,tx,instance,pos.asLong(),flesh) : null;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bloomer_prepare_error pos={} reason={} action_started=false",pos,failure.toString()); return null;
        }
    }
    private static boolean matches(ServerLevel level, BlockPos pos, Ticket ticket) {
        if (ticket == null || ticket.level != level || ticket.pos != pos.asLong()) return false;
        var e=ticket.data.spend(ticket.tx); if (e == null || e.state() != HiveSpendJournal.State.HELD) return false;
        var p=e.plan(); return p.action() == HiveSpendJournal.Action.BUILD_BLOOMER && p.cost() == 100
                && p.targetPosition() != null && p.targetPosition().longValue() == ticket.pos
                && ticket.hive.equals(p.hive()) && ticket.instance.equals(p.targetInstance());
    }
    public static boolean start(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket) {
        if (!matches(level,pos,ticket) || ticket.started || ticket.builder != builder
                || !builder.isAlive() || builder.isRemoved() || !ticket.hive.equals(HiveFocusGame.memberHive(level,builder))
                || ticket.data.isWriteFailed() || ticket.data.hasPendingPromotion(ticket.hive)
                || !siteClear(level,pos,ticket.data)
                || !FleshSupportEconomy.same(level,ticket.flesh,ticket.hive,ticket.tx)) return false;
        ticket.started=true; return true;
    }
    public static boolean cancelBeforeStart(ServerLevel level, BlockPos pos, Ticket ticket) {
        if (!matches(level,pos,ticket) || ticket.started) return false;
        settle(ticket,false); return true;
    }
    public static boolean bindBuilt(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket) {
        if (!matches(level,pos,ticket) || !ticket.started || ticket.builder != builder || !builder.isAlive() || builder.isRemoved()
                || !ticket.hive.equals(HiveFocusGame.memberHive(level,builder)) || !loaded(level,pos)
                || !level.getBlockState(pos).is(ModBlocks.SPORE_BLOOMER.get()) || !supportAndClearance(level,pos,ticket.data)
                || !FleshSupportEconomy.same(level,ticket.flesh,ticket.hive,ticket.tx)
                || !(level.getBlockEntity(pos) instanceof SporeBloomerBlockEntity bloomer)
                || bloomer.isRemoved() || !bloomer.economicIdentityValid()) return false;
        var old=ticket.data.block(pos.asLong());
        if (old != null) return old.kind()==HiveOwnership.BlockKind.BLOOMER && old.hive().equals(ticket.hive)
                && old.instance().equals(ticket.instance) && ticket.hive.equals(bloomer.economicHiveId())
                && ticket.instance.equals(bloomer.economicInstanceId());
        if (bloomer.economicHiveId() != null || !ticket.data.bindBlock(pos.asLong(),ticket.instance,ticket.hive,HiveOwnership.BlockKind.BLOOMER)) return false;
        boolean ok=bloomer.bindEconomicIdentity(ticket.hive,ticket.instance);
        if (!ok && !ticket.data.removeBlock(pos.asLong(),ticket.instance)) throw new IllegalStateException("cannot undo bloomer index");
        CarnisMod.LOGGER.info("[CarnisEconomy] event=bloomer_bind pos={} hive={} instance={} tx={} success={}",pos,ticket.hive,ticket.instance,ticket.tx,ok);
        return ok;
    }
    /** Live identity check; overhead and support can change after successful construction. */
    public static HiveOwnership.BlockBinding binding(ServerLevel level, BlockPos pos) {
        if (!loaded(level,pos) || !level.getBlockState(pos).is(ModBlocks.SPORE_BLOOMER.get())
                || !(level.getBlockEntity(pos) instanceof SporeBloomerBlockEntity bloomer)
                || bloomer.isRemoved() || !bloomer.economicIdentityValid()) return null;
        try {
            var data=HiveEconomyStore.attachExisting(level); if (data.isWriteFailed()) return null;
            var b=data.block(pos.asLong());
            return b != null && b.kind()==HiveOwnership.BlockKind.BLOOMER && !data.hasPendingPromotion(b.hive())
                    && b.hive().equals(bloomer.economicHiveId()) && b.instance().equals(bloomer.economicInstanceId()) ? b : null;
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    public static boolean finish(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket) {
        if (!matches(level,pos,ticket) || !ticket.started || ticket.builder != builder || !builder.isAlive() || builder.isRemoved()
                || !ticket.hive.equals(HiveFocusGame.memberHive(level,builder)) || !supportAndClearance(level,pos,ticket.data)
                || !FleshSupportEconomy.same(level,ticket.flesh,ticket.hive,ticket.tx)) return false;
        var b=binding(level,pos); if (b == null || !ticket.hive.equals(b.hive()) || !ticket.instance.equals(b.instance())) return false;
        settle(ticket,true); return true;
    }
    private static void settle(Ticket ticket, boolean success) {
        var result=ticket.data.settleSpend(ticket.tx,success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle bloomer " + ticket.tx);
        ticket.data.flushDurably();
        CarnisMod.LOGGER.info("[CarnisEconomy] event=bloomer_settle pos={} hive={} tx={} success={} world_save_atomic=false",BlockPos.of(ticket.pos),ticket.hive,ticket.tx,success);
    }
    public static void removed(ServerLevel level, BlockPos pos) {
        if (!(level.getBlockEntity(pos) instanceof SporeBloomerBlockEntity bloomer) || !bloomer.economicIdentityValid()
                || bloomer.economicHiveId() == null || bloomer.economicInstanceId() == null) return;
        try {
            var data=HiveEconomyStore.attachExisting(level); var b=data.block(pos.asLong());
            boolean match=b != null && b.kind()==HiveOwnership.BlockKind.BLOOMER && b.hive().equals(bloomer.economicHiveId())
                    && b.instance().equals(bloomer.economicInstanceId());
            boolean ok=match && data.removeBlock(pos.asLong(),bloomer.economicInstanceId());
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bloomer_removed pos={} hive={} instance={} registry_removed={}",pos,bloomer.economicHiveId(),bloomer.economicInstanceId(),ok);
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bloomer_remove_error pos={} reason={}",pos,failure.toString());
        }
    }
}
