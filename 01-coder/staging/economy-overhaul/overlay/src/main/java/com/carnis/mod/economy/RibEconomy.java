package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;
import java.util.UUID;

/** Paid five-segment barricade; journal and chunks do not share an atomic save. */
public final class RibEconomy {
    public enum Axis { X, Z }
    public static final class Ticket {
        private final HiveEconomyData data; private final ServerLevel level; private final LivingEntity builder;
        private final UUID hive, tx, instance; private final long pos; private final Axis axis;
        private final FleshSupportEconomy.Snapshot[] flesh;
        private final BufferSupportEconomy.Snapshot[] buffers; private final RibBuildFence.Session construction; private boolean started, bindStarted;
        private Ticket(HiveEconomyData data, ServerLevel level, LivingEntity builder, UUID hive, UUID tx, UUID instance, long pos, Axis axis, FleshSupportEconomy.Snapshot[] flesh, BufferSupportEconomy.Snapshot[] buffers, RibBuildFence.Session construction) {
            this.data=data; this.level=level; this.builder=builder; this.hive=hive; this.tx=tx; this.instance=instance; this.pos=pos; this.axis=axis; this.flesh=flesh; this.buffers=buffers; this.construction=construction;
        }
        public UUID hive() { return hive; } public UUID tx() { return tx; } public Axis axis() { return axis; }
    }
    private RibEconomy() { }
    public static BlockPos cell(BlockPos center, Axis axis, int offset) {
        if (axis == null || offset < -2 || offset > 2) throw new IllegalArgumentException("invalid rib offset");
        return center.offset(axis == Axis.X ? offset : 0,0,axis == Axis.Z ? offset : 0);
    }
    private static HiveSpendJournal.Action action(Axis axis) {
        if (axis == null) throw new IllegalArgumentException("missing axis");
        return axis == Axis.X ? HiveSpendJournal.Action.BUILD_RIB_X : HiveSpendJournal.Action.BUILD_RIB_Z;
    }
    private static boolean loaded(ServerLevel level, BlockPos pos) { return level.isInWorldBounds(pos) && level.hasChunkAt(pos); }
    private static boolean supports(ServerLevel level, BlockPos pos, Axis axis, HiveEconomyData data) {
        for (int i=-2;i<=2;i++) {
            BlockPos support=cell(pos,axis,i).offset(0,-1,0);
            if (!loaded(level,support) || !level.getBlockState(support).isSolidRender(level,support)
                    || data.block(support.asLong()) != null) return false;
        }
        var centerSupport=pos.offset(0,-1,0);
        return level.getBlockState(centerSupport).is(ModBlocks.LIVING_FLESH.get())
                && level.getBlockEntity(centerSupport) instanceof FleshTransitionBlockEntity flesh && !flesh.isRemoved();
    }
    /** Null array means a known flesh support failed ownership/claim validation. */
    private static FleshSupportEconomy.Snapshot[] captureFlesh(ServerLevel level, BlockPos pos, Axis axis, UUID hive) {
        var result=new FleshSupportEconomy.Snapshot[5];
        for (int i=-2;i<=2;i++) {
            var support=cell(pos,axis,i).offset(0,-1,0);
            if (!loaded(level,support)) return null;
            if (ReinfectBufferEconomy.kind(level.getBlockState(support)) != null) {
                result[i+2]=FleshSupportEconomy.captureAnyFlesh(level,support,hive,null);
                if (result[i+2] == null) return null;
            }
        }
        // Center must be living flesh, already required by supports().
        return result[2] == null ? null : result;
    }
    private static boolean sameFlesh(ServerLevel level, BlockPos pos, Ticket ticket) {
        for (int i=-2;i<=2;i++) {
            var support=cell(pos,ticket.axis,i).offset(0,-1,0);
            if (!loaded(level,support)) return false;
            var original=ticket.flesh[i+2];
            if (original == null) {
                // A previously non-flesh support must not become unchecked flesh mid-build.
                if (ReinfectBufferEconomy.kind(level.getBlockState(support)) != null) return false;
            } else if (!FleshSupportEconomy.sameAnyFlesh(level,original,ticket.hive,ticket.tx)) return false;
        }
        return true;
    }
    private static BufferSupportEconomy.Snapshot[] captureBuffers(ServerLevel level, BlockPos pos, Axis axis, UUID hive) {
        var result=new BufferSupportEconomy.Snapshot[5];
        for (int i=-2;i<=2;i++) {
            var support=cell(pos,axis,i).offset(0,-1,0);
            if (!loaded(level,support)) return null;
            if (TissueBufferEconomy.kind(level.getBlockState(support)) != null) {
                result[i+2]=BufferSupportEconomy.capture(level,support,hive,null);
                if (result[i+2] == null) return null;
            }
        }
        return result;
    }
    private static boolean sameBuffers(ServerLevel level, BlockPos pos, Ticket ticket) {
        for (int i=-2;i<=2;i++) {
            var support=cell(pos,ticket.axis,i).offset(0,-1,0);
            if (!loaded(level,support)) return false;
            var original=ticket.buffers[i+2];
            if (original == null) {
                if (TissueBufferEconomy.kind(level.getBlockState(support)) != null) return false;
            } else if (!BufferSupportEconomy.same(level,original,ticket.hive,ticket.tx)) return false;
        }
        return true;
    }
    private static boolean siteClear(ServerLevel level, BlockPos pos, Axis axis, HiveEconomyData data) {
        if (!supports(level,pos,axis,data)) return false;
        for (int i=-2;i<=2;i++) {
            var p=cell(pos,axis,i); if (!loaded(level,p)) return false;
            var state=level.getBlockState(p);
            if (i==0 ? !state.is(ModBlocks.SINEW_SPIKES.get()) : !state.isAir() && !state.canBeReplaced()) return false;
            if (state.hasBlockEntity() || level.getBlockEntity(p) != null || data.block(p.asLong()) != null) return false;
        }
        return true;
    }
    private static boolean complete(ServerLevel level, BlockPos pos, Axis axis) {
        for (int i=-2;i<=2;i++) {
            var p=cell(pos,axis,i);
            if (!loaded(level,p) || !level.getBlockState(p).is(ModBlocks.RIB_BARRICADE.get())
                    || !(level.getBlockEntity(p) instanceof HiveStructureBlockEntity be) || be.isRemoved()) return false;
        }
        return true;
    }
    private static boolean pending(HiveEconomyData data, UUID hive) {
        return data.hasPendingSpend(hive,HiveSpendJournal.Action.BUILD_RIB_X) || data.hasPendingSpend(hive,HiveSpendJournal.Action.BUILD_RIB_Z);
    }
    /** Spikes and other unrecognised supports lack trustworthy ownership. */
    public static boolean mayBuild(ServerLevel level, BlockPos pos, LivingEntity builder, Axis axis) {
        if (pos == null || axis == null || builder == null || !builder.isAlive() || builder.isRemoved()) return false;
        UUID hive=HiveFocusGame.memberHive(level,builder); if (hive == null) return false;
        try {
            var data=HiveEconomyStore.attachExisting(level);
            return !pending(data,hive) && data.mayPrepareSpend(hive,action(axis),pos.asLong(),UUID.randomUUID())
                    && siteClear(level,pos,axis,data) && captureFlesh(level,pos,axis,hive) != null
                    && captureBuffers(level,pos,axis,hive) != null
                    && RibBuildFence.capture(level,data,pos,axis,hive,UUID.randomUUID()) != null;
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    /** Match original X-first preference but skip an economically unavailable orientation. */
    public static Axis chooseAxis(ServerLevel level, BlockPos pos, LivingEntity builder) {
        if (mayBuild(level,pos,builder,Axis.X)) return Axis.X;
        return mayBuild(level,pos,builder,Axis.Z) ? Axis.Z : null;
    }
    public static Ticket begin(ServerLevel level, BlockPos pos, LivingEntity builder, Axis axis) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (!mayBuild(level,pos,builder,axis)) return null;
        UUID hive=HiveFocusGame.memberHive(level,builder);
        try {
            var data=HiveEconomyStore.attachExisting(level); UUID tx=UUID.randomUUID(), instance=UUID.randomUUID();
            if (hive == null || pending(data,hive)) return null;
            var flesh=captureFlesh(level,pos,axis,hive); if (flesh == null) return null;
            var buffers=captureBuffers(level,pos,axis,hive); if (buffers == null) return null;
            var construction=RibBuildFence.capture(level,data,pos,axis,hive,instance); if (construction == null) return null;
            var plan=HiveSpendJournal.Plan.initialPriceAt(tx,hive,action(axis),pos.asLong(),instance);
            var result=data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=rib_prepare pos={} axis={} hive={} instance={} tx={} amount={} result={}",pos,axis,hive,instance,tx,plan.cost(),result);
            return result == HiveSpendJournal.Result.APPLIED ? new Ticket(data,level,builder,hive,tx,instance,pos.asLong(),axis,flesh,buffers,construction) : null;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=rib_prepare_error pos={} axis={} reason={} action_started=false",pos,axis,failure.toString()); return null;
        }
    }
    private static boolean matches(ServerLevel level, BlockPos pos, Ticket ticket) {
        if (ticket == null || ticket.level != level || ticket.pos != pos.asLong()) return false;
        var e=ticket.data.spend(ticket.tx); if (e == null || e.state() != HiveSpendJournal.State.HELD) return false;
        var p=e.plan(); return p.action() == action(ticket.axis) && p.cost() == 100
                && p.targetPosition() != null && p.targetPosition().longValue() == ticket.pos
                && ticket.hive.equals(p.hive()) && ticket.instance.equals(p.targetInstance());
    }
    private static boolean sameBuilder(ServerLevel level, LivingEntity builder, Ticket ticket) {
        return ticket.builder == builder && builder.isAlive() && !builder.isRemoved()
                && ticket.hive.equals(HiveFocusGame.memberHive(level,builder));
    }
    public static boolean start(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket) {
        if (!matches(level,pos,ticket) || ticket.started || !sameBuilder(level,builder,ticket)
                || ticket.data.isWriteFailed() || ticket.data.hasPendingPromotion(ticket.hive) || !siteClear(level,pos,ticket.axis,ticket.data)
                || !sameFlesh(level,pos,ticket) || !sameBuffers(level,pos,ticket)
                || !RibBuildFence.initial(ticket.construction,ticket.tx)) return false;
        ticket.started=true; return true;
    }
    public static boolean cancelBeforeStart(ServerLevel level, BlockPos pos, Ticket ticket) {
        if (!matches(level,pos,ticket) || ticket.started) return false;
        settle(ticket,false); return true;
    }
    private static boolean active(ServerLevel level,BlockPos pos,LivingEntity builder,Ticket ticket) {
        return matches(level,pos,ticket) && ticket.started && sameBuilder(level,builder,ticket)
                && !ticket.data.isWriteFailed() && !ticket.data.hasPendingPromotion(ticket.hive)
                && supports(level,pos,ticket.axis,ticket.data) && sameFlesh(level,pos,ticket) && sameBuffers(level,pos,ticket);
    }
    /** Caller also verifies the original cell state and NBT immediately before set. */
    public static boolean canPlacePart(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket, int offset) {
        return active(level,pos,builder,ticket) && !ticket.bindStarted && RibBuildFence.canPlace(ticket.construction,ticket.tx,offset);
    }
    public static boolean acceptPart(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket, int offset) {
        return active(level,pos,builder,ticket) && !ticket.bindStarted && RibBuildFence.accept(ticket.construction,ticket.tx,offset);
    }
    private static boolean indexMatches(BlockPos pos,Ticket ticket) {
        var b=ticket.data.block(pos.asLong());
        return b!=null && b.kind()==HiveOwnership.BlockKind.RIB && ticket.hive.equals(b.hive()) && ticket.instance.equals(b.instance());
    }
    public static boolean bindBuilt(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket) {
        if (!active(level,pos,builder,ticket) || !complete(level,pos,ticket.axis)
                || !RibBuildFence.complete(ticket.construction,ticket.tx,ticket.bindStarted ? RibBuildFence.Identity.PARTIAL : RibBuildFence.Identity.UNBOUND)) return false;
        if (ticket.bindStarted) {
            if (!indexMatches(pos,ticket)) return false;
        } else {
            if (ticket.data.block(pos.asLong()) != null || !ticket.data.bindBlock(pos.asLong(),ticket.instance,ticket.hive,HiveOwnership.BlockKind.RIB)) return false;
            ticket.bindStarted=true;
        }
        for (int i=-2;i<=2;i++) {
            if (!active(level,pos,builder,ticket) || !indexMatches(pos,ticket)
                    || !RibBuildFence.complete(ticket.construction,ticket.tx,RibBuildFence.Identity.PARTIAL)
                    || !RibBuildFence.entity(ticket.construction,i).bindEconomicRib(ticket.hive,ticket.instance)) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=rib_bind_uncertain pos={} axis={} hive={} tx={} offset={} held=true",pos,ticket.axis,ticket.hive,ticket.tx,i); return false;
            }
        }
        if (!active(level,pos,builder,ticket) || !indexMatches(pos,ticket)
                || !RibBuildFence.complete(ticket.construction,ticket.tx,RibBuildFence.Identity.BOUND)) return false;
        CarnisMod.LOGGER.info("[CarnisEconomy] event=rib_bind pos={} axis={} hive={} instance={} tx={} success=true",pos,ticket.axis,ticket.hive,ticket.instance,ticket.tx); return true;
    }
    /** Axis comes from the non-refunded journal record, never inferred from adjacent fences. */
    private static Axis journalAxis(HiveEconomyData data, HiveOwnership.BlockBinding b) {
        Axis result=null;
        for (var e : data.spendEntries()) {
            var p=e.plan();
            if (e.state()==HiveSpendJournal.State.REFUNDED || p.targetPosition()==null || p.targetPosition().longValue()!=b.position()
                    || !b.hive().equals(p.hive()) || !b.instance().equals(p.targetInstance())) continue;
            Axis a=p.action()==HiveSpendJournal.Action.BUILD_RIB_X ? Axis.X : p.action()==HiveSpendJournal.Action.BUILD_RIB_Z ? Axis.Z : null;
            if (a != null) { if (p.cost() != action(a).price() || result != null) return null; result=a; }
        }
        return result;
    }
    private static boolean identityMatchesAll(ServerLevel level, BlockPos pos, Axis axis, UUID hive, UUID instance, HiveEconomyData data) {
        for (int i=-2;i<=2;i++) {
            var be=(HiveStructureBlockEntity)level.getBlockEntity(cell(pos,axis,i));
            if (!be.economicIdentityValid() || !hive.equals(be.economicHiveId()) || !instance.equals(be.economicInstanceId())
                    || i != 0 && data.block(cell(pos,axis,i).asLong()) != null) return false;
        }
        return true;
    }
    public static HiveOwnership.BlockBinding binding(ServerLevel level, BlockPos pos) {
        if (!loaded(level,pos) || !level.getBlockState(pos).is(ModBlocks.RIB_BARRICADE.get())
                || !(level.getBlockEntity(pos) instanceof HiveStructureBlockEntity center) || center.isRemoved() || !center.economicIdentityValid()) return null;
        try {
            var data=HiveEconomyStore.attachExisting(level); if (data.isWriteFailed()) return null;
            var b=data.block(pos.asLong());
            if (b==null || b.kind()!=HiveOwnership.BlockKind.RIB || data.hasPendingPromotion(b.hive())
                    || !b.hive().equals(center.economicHiveId()) || !b.instance().equals(center.economicInstanceId())) return null;
            Axis axis=journalAxis(data,b);
            return axis != null && complete(level,pos,axis) && identityMatchesAll(level,pos,axis,b.hive(),b.instance(),data) ? b : null;
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    public static boolean finish(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket) {
        if (!active(level,pos,builder,ticket) || !ticket.bindStarted || !complete(level,pos,ticket.axis)
                || !RibBuildFence.complete(ticket.construction,ticket.tx,RibBuildFence.Identity.BOUND)) return false;
        var b=binding(level,pos); if (b == null || !ticket.hive.equals(b.hive()) || !ticket.instance.equals(b.instance())) return false;
        settle(ticket,true); return true;
    }
    private static void settle(Ticket ticket, boolean success) {
        var result=ticket.data.settleSpend(ticket.tx,success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle rib " + ticket.tx);
        ticket.data.flushDurably();
        CarnisMod.LOGGER.info("[CarnisEconomy] event=rib_settle pos={} axis={} hive={} tx={} success={} world_save_atomic=false",BlockPos.of(ticket.pos),ticket.axis,ticket.hive,ticket.tx,success);
    }
    public static void removed(ServerLevel level, BlockPos pos) {
        if (!(level.getBlockEntity(pos) instanceof HiveStructureBlockEntity be) || !be.economicIdentityValid()
                || be.economicHiveId()==null || be.economicInstanceId()==null) return;
        try {
            var data=HiveEconomyStore.attachExisting(level); var b=data.block(pos.asLong());
            boolean match=b != null && b.kind()==HiveOwnership.BlockKind.RIB && b.hive().equals(be.economicHiveId()) && b.instance().equals(be.economicInstanceId());
            boolean ok=match && data.removeBlock(pos.asLong(),be.economicInstanceId());
            CarnisMod.LOGGER.info("[CarnisEconomy] event=rib_removed pos={} hive={} instance={} registry_removed={}",pos,be.economicHiveId(),be.economicInstanceId(),ok);
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=rib_remove_error pos={} reason={}",pos,failure.toString());
        }
    }
}
