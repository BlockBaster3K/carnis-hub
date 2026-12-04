package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.SynapticPylonBlock;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.block.entity.NeuralMossBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;
import java.util.UUID;

/** Experimental paid four-part pylon; neither live checks nor the journal are crash-atomic with chunks. */
public final class SynapticPylonEconomy {
    private static final SynapticPylonBlock.Part[] PARTS = {SynapticPylonBlock.Part.BASE, SynapticPylonBlock.Part.LOWER,
            SynapticPylonBlock.Part.UPPER, SynapticPylonBlock.Part.CROWN};
    public static final class Ticket {
        private final HiveEconomyData data; private final ServerLevel level; private final LivingEntity builder;
        private final UUID hive, tx, instance; private final long pos; private final FleshSupportEconomy.Snapshot flesh; private final PylonBuildFence.Session construction; private boolean started, bindStarted;
        private Ticket(HiveEconomyData data, ServerLevel level, LivingEntity builder, UUID hive, UUID tx, UUID instance, long pos, FleshSupportEconomy.Snapshot flesh, PylonBuildFence.Session construction) {
            this.data=data; this.level=level; this.builder=builder; this.hive=hive; this.tx=tx; this.instance=instance; this.pos=pos; this.flesh=flesh; this.construction=construction;
        }
        public UUID hive() { return hive; } public UUID tx() { return tx; }
    }
    private SynapticPylonEconomy() { }
    private static boolean loaded(ServerLevel level, BlockPos pos) { return level.isInWorldBounds(pos) && level.hasChunkAt(pos); }
    private static boolean supportValid(ServerLevel level, BlockPos pos, HiveEconomyData data) {
        var p=pos.offset(0,-1,0);
        return loaded(level,p) && level.getBlockState(p).is(ModBlocks.LIVING_FLESH.get())
                && level.getBlockEntity(p) instanceof FleshTransitionBlockEntity flesh && !flesh.isRemoved()
                && data.block(p.asLong()) == null;
    }
    private static boolean siteClear(ServerLevel level, BlockPos pos, HiveEconomyData data) {
        if (!supportValid(level,pos,data) || !loaded(level,pos) || !level.getBlockState(pos).is(ModBlocks.NEURAL_MOSS.get())
                || !(level.getBlockEntity(pos) instanceof NeuralMossBlockEntity moss) || moss.isRemoved() || data.block(pos.asLong()) != null) return false;
        for (int dy=1;dy<=3;dy++) {
            var cell=pos.offset(0,dy,0); if (!loaded(level,cell)) return false;
            var state=level.getBlockState(cell);
            if ((!state.isAir() && !state.canBeReplaced()) || state.hasBlockEntity()
                    || level.getBlockEntity(cell) != null || data.block(cell.asLong()) != null) return false;
        }
        return true;
    }
    private static boolean complete(ServerLevel level, BlockPos pos) {
        for (int dy=0;dy<PARTS.length;dy++) {
            var cell=pos.offset(0,dy,0); if (!loaded(level,cell)) return false;
            var state=level.getBlockState(cell);
            if (!state.is(ModBlocks.SYNAPTIC_PYLON.get()) || state.getValue(SynapticPylonBlock.PART) != PARTS[dy]
                    || !(level.getBlockEntity(cell) instanceof HiveStructureBlockEntity be) || be.isRemoved()) return false;
        }
        return true;
    }
    /** Moss is unowned; a confirmed support must belong to this builder. */
    public static boolean mayBuild(ServerLevel level, BlockPos pos, LivingEntity builder) {
        if (pos == null || builder == null || !builder.isAlive() || builder.isRemoved()) return false;
        UUID hive=HiveFocusGame.memberHive(level,builder); if (hive == null) return false;
        try {
            var data=HiveEconomyStore.attachExisting(level);
            return !data.hasPendingSpend(hive,HiveSpendJournal.Action.BUILD_SYNAPTIC_PYLON)
                    && data.mayPrepareSpend(hive,HiveSpendJournal.Action.BUILD_SYNAPTIC_PYLON,pos.asLong(),UUID.randomUUID())
                    && siteClear(level,pos,data) && FleshSupportEconomy.capture(level,pos.offset(0,-1,0),hive,null) != null
                    && PylonBuildFence.capture(level,data,pos,hive,UUID.randomUUID()) != null;
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    public static Ticket begin(ServerLevel level, BlockPos pos, LivingEntity builder) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (!mayBuild(level,pos,builder)) return null;
        UUID hive=HiveFocusGame.memberHive(level,builder);
        try {
            var data=HiveEconomyStore.attachExisting(level); UUID tx=UUID.randomUUID(), instance=UUID.randomUUID();
            if (hive == null || data.hasPendingSpend(hive,HiveSpendJournal.Action.BUILD_SYNAPTIC_PYLON)) return null;
            var flesh=FleshSupportEconomy.capture(level,pos.offset(0,-1,0),hive,null); if (flesh == null) return null;
            var construction=PylonBuildFence.capture(level,data,pos,hive,instance); if (construction == null) return null;
            var plan=HiveSpendJournal.Plan.initialPriceAt(tx,hive,HiveSpendJournal.Action.BUILD_SYNAPTIC_PYLON,pos.asLong(),instance);
            var result=data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=synaptic_pylon_prepare pos={} hive={} instance={} tx={} amount={} result={}",pos,hive,instance,tx,plan.cost(),result);
            return result == HiveSpendJournal.Result.APPLIED ? new Ticket(data,level,builder,hive,tx,instance,pos.asLong(),flesh,construction) : null;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=synaptic_pylon_prepare_error pos={} reason={} action_started=false",pos,failure.toString()); return null;
        }
    }
    private static boolean matches(ServerLevel level, BlockPos pos, Ticket ticket) {
        if (ticket == null || ticket.level != level || ticket.pos != pos.asLong()) return false;
        var e=ticket.data.spend(ticket.tx); if (e == null || e.state() != HiveSpendJournal.State.HELD) return false;
        var p=e.plan(); return p.action() == HiveSpendJournal.Action.BUILD_SYNAPTIC_PYLON && p.cost() == 100
                && p.targetPosition() != null && p.targetPosition().longValue() == ticket.pos
                && ticket.hive.equals(p.hive()) && ticket.instance.equals(p.targetInstance());
    }
    private static boolean sameBuilder(ServerLevel level, LivingEntity builder, Ticket ticket) {
        return ticket.builder == builder && builder.isAlive() && !builder.isRemoved()
                && ticket.hive.equals(HiveFocusGame.memberHive(level,builder));
    }
    public static boolean start(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket) {
        if (!matches(level,pos,ticket) || ticket.started || !sameBuilder(level,builder,ticket)
                || ticket.data.isWriteFailed() || ticket.data.hasPendingPromotion(ticket.hive) || !siteClear(level,pos,ticket.data)
                || !PylonBuildFence.initial(ticket.construction,ticket.tx) || !FleshSupportEconomy.same(level,ticket.flesh,ticket.hive,ticket.tx)) return false;
        ticket.started=true; return true;
    }
    public static boolean cancelBeforeStart(ServerLevel level, BlockPos pos, Ticket ticket) {
        if (!matches(level,pos,ticket) || ticket.started) return false;
        settle(ticket,false); return true;
    }
    private static boolean active(ServerLevel level,BlockPos pos,LivingEntity builder,Ticket ticket) {
        return matches(level,pos,ticket) && ticket.started && sameBuilder(level,builder,ticket)
                && !ticket.data.isWriteFailed() && !ticket.data.hasPendingPromotion(ticket.hive)
                && supportValid(level,pos,ticket.data) && FleshSupportEconomy.same(level,ticket.flesh,ticket.hive,ticket.tx);
    }
    /** The caller also compares the original cell state and NBT immediately before replacement. */
    public static boolean canPlacePart(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket, int dy) {
        return active(level,pos,builder,ticket) && !ticket.bindStarted && PylonBuildFence.canPlace(ticket.construction,ticket.tx,dy);
    }
    public static boolean acceptPart(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket, int dy) {
        return active(level,pos,builder,ticket) && !ticket.bindStarted && PylonBuildFence.accept(ticket.construction,ticket.tx,dy);
    }
    private static boolean indexMatches(BlockPos pos,Ticket ticket) {
        var index=ticket.data.block(pos.asLong());
        return index!=null && index.kind()==HiveOwnership.BlockKind.SYNAPTIC_PYLON
                && ticket.hive.equals(index.hive()) && ticket.instance.equals(index.instance());
    }
    public static boolean bindBuilt(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket) {
        if (!active(level,pos,builder,ticket) || !complete(level,pos)
                || !PylonBuildFence.complete(ticket.construction,ticket.tx,
                        ticket.bindStarted ? PylonBuildFence.Identity.PARTIAL : PylonBuildFence.Identity.UNBOUND)) return false;
        var old=ticket.data.block(pos.asLong());
        if (ticket.bindStarted) {
            if (old == null || old.kind()!=HiveOwnership.BlockKind.SYNAPTIC_PYLON || !old.hive().equals(ticket.hive)
                    || !old.instance().equals(ticket.instance)) return false;
        } else {
            if (old != null || !ticket.data.bindBlock(pos.asLong(),ticket.instance,ticket.hive,HiveOwnership.BlockKind.SYNAPTIC_PYLON)) return false;
            ticket.bindStarted=true;
        }
        for (int dy=0;dy<PARTS.length;dy++) {
            if (!active(level,pos,builder,ticket) || !indexMatches(pos,ticket) || !PylonBuildFence.complete(ticket.construction,ticket.tx,PylonBuildFence.Identity.PARTIAL)
                    || !PylonBuildFence.entity(ticket.construction,dy).bindEconomicPylon(ticket.hive,ticket.instance)) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=synaptic_pylon_bind_uncertain pos={} hive={} tx={} part={} held=true",pos,ticket.hive,ticket.tx,dy);
                return false;
            }
        }
        if (!active(level,pos,builder,ticket) || !indexMatches(pos,ticket) || !PylonBuildFence.complete(ticket.construction,ticket.tx,PylonBuildFence.Identity.BOUND)) return false;
        CarnisMod.LOGGER.info("[CarnisEconomy] event=synaptic_pylon_bind pos={} hive={} instance={} tx={} success=true",pos,ticket.hive,ticket.instance,ticket.tx);
        return true;
    }
    private static boolean identityMatchesAll(ServerLevel level, BlockPos pos, UUID hive, UUID instance) {
        for (int dy=0;dy<PARTS.length;dy++) {
            var part=(HiveStructureBlockEntity) level.getBlockEntity(pos.offset(0,dy,0));
            if (!part.economicIdentityValid() || !hive.equals(part.economicHiveId()) || !instance.equals(part.economicInstanceId())) return false;
        }
        return true;
    }
    public static HiveOwnership.BlockBinding binding(ServerLevel level, BlockPos pos) {
        if (!complete(level,pos) || !(level.getBlockEntity(pos) instanceof HiveStructureBlockEntity base) || !base.economicIdentityValid()) return null;
        try {
            var data=HiveEconomyStore.attachExisting(level); if (data.isWriteFailed()) return null;
            var b=data.block(pos.asLong());
            return b != null && b.kind()==HiveOwnership.BlockKind.SYNAPTIC_PYLON && !data.hasPendingPromotion(b.hive())
                    && b.hive().equals(base.economicHiveId()) && b.instance().equals(base.economicInstanceId())
                    && identityMatchesAll(level,pos,b.hive(),b.instance()) ? b : null;
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    public static boolean finish(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket) {
        if (!active(level,pos,builder,ticket) || !ticket.bindStarted
                || !PylonBuildFence.complete(ticket.construction,ticket.tx,PylonBuildFence.Identity.BOUND)) return false;
        var b=binding(level,pos); if (b == null || !ticket.hive.equals(b.hive()) || !ticket.instance.equals(b.instance())) return false;
        settle(ticket,true); return true;
    }
    private static void settle(Ticket ticket, boolean success) {
        var result=ticket.data.settleSpend(ticket.tx,success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle synaptic pylon " + ticket.tx);
        ticket.data.flushDurably();
        CarnisMod.LOGGER.info("[CarnisEconomy] event=synaptic_pylon_settle pos={} hive={} tx={} success={} world_save_atomic=false",BlockPos.of(ticket.pos),ticket.hive,ticket.tx,success);
    }
    /** Invoked before any segment removal; only a matching index at this exact position is removed. */
    public static void removed(ServerLevel level, BlockPos pos) {
        if (!(level.getBlockEntity(pos) instanceof HiveStructureBlockEntity base) || !base.economicIdentityValid()
                || base.economicHiveId() == null || base.economicInstanceId() == null) return;
        try {
            var data=HiveEconomyStore.attachExisting(level); var b=data.block(pos.asLong());
            boolean match=b != null && b.kind()==HiveOwnership.BlockKind.SYNAPTIC_PYLON && b.hive().equals(base.economicHiveId())
                    && b.instance().equals(base.economicInstanceId());
            boolean ok=match && data.removeBlock(pos.asLong(),base.economicInstanceId());
            CarnisMod.LOGGER.info("[CarnisEconomy] event=synaptic_pylon_removed pos={} hive={} instance={} registry_removed={}",pos,base.economicHiveId(),base.economicInstanceId(),ok);
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=synaptic_pylon_remove_error pos={} reason={}",pos,failure.toString());
        }
    }
}
