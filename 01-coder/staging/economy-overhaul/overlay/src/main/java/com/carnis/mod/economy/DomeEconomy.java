package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.NervePillarBlockEntity;
import com.carnis.mod.block.entity.NerveDomeCoreBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

/** An experimental five-cell upgrade. A durable journal is NOT an atomic world save. */
public final class DomeEconomy {
    public static final class Ticket {
        private final HiveEconomyData data; private final UUID hive, oldInstance, tx; private final long core;
        private final ServerLevel level; private final LivingEntity builder; private final NervePillarBlockEntity pillar;
        private final DomeShellFence.Snapshot[] shells; private final boolean[] placed = new boolean[4]; private boolean started; private NerveDomeCoreBlockEntity newCore;
        private Ticket(HiveEconomyData data, UUID hive, UUID oldInstance, UUID tx, long core, ServerLevel level,
                       LivingEntity builder, NervePillarBlockEntity pillar, DomeShellFence.Snapshot[] shells) {
            this.data=data; this.hive=hive; this.oldInstance=oldInstance; this.tx=tx; this.core=core;
            this.level=level; this.builder=builder; this.pillar=pillar; this.shells=shells;
        }
        public HiveEconomyData data() { return data; } public UUID hive() { return hive; }
        public UUID oldInstance() { return oldInstance; } public UUID tx() { return tx; } public long core() { return core; }
    }
    private DomeEconomy() { }
    public static UUID newInstance(UUID tx) {
        return UUID.nameUUIDFromBytes(("carnis:dome:instance:" + tx).getBytes(StandardCharsets.UTF_8));
    }
    private static boolean loaded(ServerLevel level, BlockPos pos) {
        return !level.isOutsideBuildHeight(pos) && level.hasChunkAt(pos);
    }
    /** Do not force-load cells or build a shell shared with any other core. */
    private static boolean neighborhoodClear(ServerLevel level, BlockPos core) {
        for (int dx : new int[] {-1, 1}) for (int dz : new int[] {-1, 1}) {
            var shell = core.offset(dx, 0, dz);
            if (!loaded(level, shell)) return false;
            for (int x : new int[] {-1, 1}) for (int z : new int[] {-1, 1}) {
                var possible = shell.offset(x, 0, z);
                if (!loaded(level, possible)) return false;
                if (!possible.equals(core) && level.getBlockState(possible).is(ModBlocks.NERVE_DOME_CORE.get())) return false;
            }
        }
        return true;
    }
    private static DomeShellFence.Snapshot[] captureShells(ServerLevel level, BlockPos core, UUID hive) {
        if (!loaded(level,core) || !neighborhoodClear(level,core)) return null;
        var shells=new DomeShellFence.Snapshot[4]; int i=0;
        for (int dx : new int[] {-1,1}) for (int dz : new int[] {-1,1}) {
            shells[i]=DomeShellFence.capture(level,core.offset(dx,0,dz),hive,null);
            if (shells[i++] == null) return null;
        }
        return shells;
    }
    private static boolean originalShells(ServerLevel level, Ticket ticket) {
        for (var shell:ticket.shells) if (!DomeShellFence.same(level,shell,ticket.hive,ticket.tx)) return false;
        return true;
    }
    private static boolean sameBuilder(ServerLevel level, LivingEntity builder, Ticket t) {
        return t.builder == builder && builder != null && builder.isAlive() && !builder.isRemoved()
                && t.hive.equals(HiveFocusGame.memberHive(level,builder));
    }
    private static boolean originalPillar(ServerLevel level, BlockPos pos, Ticket t) {
        var b=PillarEconomy.binding(level,pos);
        return level.getBlockEntity(pos) == t.pillar && b != null && t.hive.equals(b.hive()) && t.oldInstance.equals(b.instance());
    }
    private static boolean currentCore(ServerLevel level, BlockPos pos, Ticket t) {
        return loaded(level,pos) && level.getBlockState(pos).is(ModBlocks.NERVE_DOME_CORE.get())
                && t.newCore != null && level.getBlockEntity(pos) == t.newCore && !t.newCore.isRemoved();
    }
    private static boolean unboundCore(ServerLevel level, BlockPos pos, Ticket t) {
        return currentCore(level,pos,t) && t.newCore.economicIdentityValid()
                && t.newCore.economicHiveId() == null && t.newCore.economicInstanceId() == null;
    }
    private static boolean placedShellsIntact(ServerLevel level, Ticket t) {
        for (int i=0; i<t.shells.length; i++) if (t.placed[i]) {
            var pos=t.shells[i].pos();
            if (!loaded(level,pos) || !level.getBlockState(pos).is(ModBlocks.NERVE_DOME_SHELL.get())
                    || level.getBlockEntity(pos) != null || t.data.block(pos.asLong()) != null
                    || t.data.claimsPromotionPosition(pos.asLong()) || t.data.claimsSpendPositionExcept(pos.asLong(),t.tx)) return false;
        }
        return true;
    }
    private static boolean shellsFinished(ServerLevel level, Ticket t) {
        for (int i=0; i<t.shells.length; i++) {
            if (!t.placed[i]) return false;
            var pos=t.shells[i].pos();
            if (!loaded(level,pos) || !level.getBlockState(pos).is(ModBlocks.NERVE_DOME_SHELL.get())
                    || level.getBlockEntity(pos) != null || t.data.block(pos.asLong()) != null
                    || t.data.claimsPromotionPosition(pos.asLong()) || t.data.claimsSpendPositionExcept(pos.asLong(),t.tx)) return false;
        }
        return true;
    }
    private static boolean complete(ServerLevel level, BlockPos core) {
        if (!loaded(level, core) || !neighborhoodClear(level, core)
                || !level.getBlockState(core).is(ModBlocks.NERVE_DOME_CORE.get())) return false;
        for (int dx : new int[] {-1, 1}) for (int dz : new int[] {-1, 1})
            if (!level.getBlockState(core.offset(dx, 0, dz)).is(ModBlocks.NERVE_DOME_SHELL.get())) return false;
        return true;
    }
    public static boolean mayUpgrade(ServerLevel level, BlockPos pos, LivingEntity builder) {
        UUID hive = HiveFocusGame.memberHive(level, builder); var pillar = PillarEconomy.binding(level, pos);
        if (hive == null || pillar == null || !hive.equals(pillar.hive())) return false;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            return !data.hasPendingSpend(hive, HiveSpendJournal.Action.UPGRADE_DOME)
                    && data.mayPrepareSpend(hive, HiveSpendJournal.Action.UPGRADE_DOME, pos.asLong(), pillar.instance())
                    && captureShells(level, pos, hive) != null;
        }
        catch (IOException | IllegalStateException failure) { return false; }
    }
    public static Ticket begin(ServerLevel level, BlockPos pos, LivingEntity builder) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (!mayUpgrade(level, pos, builder)) return null;
        var pillar = PillarEconomy.binding(level, pos);
        if (pillar == null || !(level.getBlockEntity(pos) instanceof NervePillarBlockEntity physical)) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.hasPendingSpend(pillar.hive(), HiveSpendJournal.Action.UPGRADE_DOME)) return null;
            var shells=captureShells(level,pos,pillar.hive()); if (shells == null) return null;
            UUID tx = UUID.randomUUID();
            var plan = HiveSpendJournal.Plan.initialPriceAt(tx, pillar.hive(), HiveSpendJournal.Action.UPGRADE_DOME, pos.asLong(), pillar.instance());
            var result = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=dome_prepare pos={} hive={} old_instance={} new_instance={} tx={} amount={} result={}",
                    pos, pillar.hive(), pillar.instance(), newInstance(tx), tx, plan.cost(), result);
            return result == HiveSpendJournal.Result.APPLIED ? new Ticket(data, pillar.hive(), pillar.instance(), tx, pos.asLong(), level, builder, physical, shells) : null;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=dome_prepare_error pos={} reason={}", pos, failure.toString()); return null;
        }
    }
    private static boolean ticketMatches(Ticket ticket, BlockPos pos) {
        if (ticket == null || ticket.core() != pos.asLong()) return false;
        var e = ticket.data().spend(ticket.tx()); if (e == null || e.state() != HiveSpendJournal.State.HELD) return false;
        var p = e.plan(); return p.action() == HiveSpendJournal.Action.UPGRADE_DOME && ticket.hive().equals(p.hive())
                && p.targetPosition() != null && p.targetPosition().longValue() == ticket.core()
                && ticket.oldInstance().equals(p.targetInstance());
    }
    /** Immediately before the first mutation; never refund after this point. */
    public static boolean start(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket t) {
        if (!ticketMatches(t,pos) || t.level != level || t.started || t.data.isWriteFailed()
                || t.data.hasPendingPromotion(t.hive) || !sameBuilder(level,builder,t) || !originalPillar(level,pos,t)
                || !neighborhoodClear(level,pos) || !originalShells(level,t)) return false;
        t.started=true; return true;
    }
    /** Capture the new physical core after the suppressed automatic placement. */
    public static boolean acceptCore(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket t) {
        if (!ticketMatches(t,pos) || t.level != level || !t.started || t.newCore != null || !sameBuilder(level,builder,t)
                || t.data.isWriteFailed() || t.data.hasPendingPromotion(t.hive) || !loaded(level,pos)
                || !level.getBlockState(pos).is(ModBlocks.NERVE_DOME_CORE.get()) || t.data.block(pos.asLong()) != null
                || !(level.getBlockEntity(pos) instanceof NerveDomeCoreBlockEntity dome) || dome.isRemoved()
                || !dome.economicIdentityValid() || dome.economicHiveId() != null || dome.economicInstanceId() != null) return false;
        t.newCore=dome; return true;
    }
    public static boolean canPlaceShell(ServerLevel level, BlockPos pos, BlockPos shell, LivingEntity builder, Ticket t) {
        if (!ticketMatches(t,pos) || t.level != level || !t.started || t.data.isWriteFailed()
                || t.data.hasPendingPromotion(t.hive) || !sameBuilder(level,builder,t) || !unboundCore(level,pos,t)
                || !neighborhoodClear(level,pos) || !placedShellsIntact(level,t)) return false;
        for (int i=0; i<t.shells.length; i++) if (t.shells[i].pos().equals(shell))
            return !t.placed[i] && DomeShellFence.same(level,t.shells[i],t.hive,t.tx);
        return false;
    }
    /** Only record a shell after the caller has performed its guarded placement. */
    public static boolean acceptShell(ServerLevel level, BlockPos pos, BlockPos shell, LivingEntity builder, Ticket t) {
        if (!ticketMatches(t,pos) || t.level != level || !t.started || t.data.isWriteFailed()
                || t.data.hasPendingPromotion(t.hive) || !sameBuilder(level,builder,t) || !unboundCore(level,pos,t)
                || !neighborhoodClear(level,pos) || !placedShellsIntact(level,t)) return false;
        for (int i=0; i<t.shells.length; i++) if (t.shells[i].pos().equals(shell)) {
            if (t.placed[i] || !loaded(level,shell) || !level.getBlockState(shell).is(ModBlocks.NERVE_DOME_SHELL.get())
                    || level.getBlockEntity(shell) != null || t.data.block(shell.asLong()) != null
                    || t.data.claimsPromotionPosition(shell.asLong()) || t.data.claimsSpendPositionExcept(shell.asLong(),t.tx)) return false;
            t.placed[i]=true; return true;
        }
        return false;
    }
    public static boolean bindBuilt(ServerLevel level, BlockPos pos, LivingEntity builder, Ticket ticket) {
        if (!ticketMatches(ticket, pos) || ticket.level != level || !ticket.started || !sameBuilder(level,builder,ticket)
                || ticket.data.isWriteFailed() || ticket.data.hasPendingPromotion(ticket.hive) || !currentCore(level,pos,ticket)
                || !complete(level,pos) || !shellsFinished(level,ticket)) return false;
        var dome=ticket.newCore;
        if (!dome.economicIdentityValid()) return false;
        var data = ticket.data(); UUID instance = newInstance(ticket.tx());
        var old = data.block(pos.asLong());
        if (old != null) return old.kind() == HiveOwnership.BlockKind.DOME && old.hive().equals(ticket.hive())
                && old.instance().equals(instance) && ticket.hive().equals(dome.economicHiveId()) && instance.equals(dome.economicInstanceId());
        if (dome.economicHiveId() != null || !data.bindBlock(pos.asLong(), instance, ticket.hive(), HiveOwnership.BlockKind.DOME)) return false;
        boolean ok = dome.bindEconomicIdentity(ticket.hive(), instance);
        if (!ok && !data.removeBlock(pos.asLong(), instance)) throw new IllegalStateException("cannot undo dome index");
        CarnisMod.LOGGER.info("[CarnisEconomy] event=dome_bind pos={} hive={} instance={} tx={} success={}", pos, ticket.hive(), instance, ticket.tx(), ok);
        return ok;
    }
    public static HiveOwnership.BlockBinding binding(ServerLevel level, BlockPos pos) {
        if (!complete(level, pos) || !(level.getBlockEntity(pos) instanceof NerveDomeCoreBlockEntity dome)
                || dome.isRemoved() || !dome.economicIdentityValid()) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level); if (data.isWriteFailed()) return null;
            var b = data.block(pos.asLong());
            return b != null && b.kind() == HiveOwnership.BlockKind.DOME && !data.hasPendingPromotion(b.hive())
                    && b.hive().equals(dome.economicHiveId()) && b.instance().equals(dome.economicInstanceId()) ? b : null;
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    /** Refund only if no world change was attempted, not merely after restoring block states. */
    public static boolean settle(ServerLevel level, BlockPos pos, Ticket ticket, boolean success, boolean noWorldAction) {
        if (!ticketMatches(ticket, pos) || ticket.level != level) return false;
        var b = success ? binding(level, pos) : PillarEconomy.binding(level, pos);
        boolean proof = b != null && ticket.hive().equals(b.hive()) && (success
                ? ticket.started && sameBuilder(level,ticket.builder,ticket) && currentCore(level,pos,ticket)
                    && shellsFinished(level,ticket) && newInstance(ticket.tx()).equals(b.instance())
                : !ticket.started && noWorldAction && originalPillar(level,pos,ticket) && ticket.oldInstance().equals(b.instance()));
        if (!proof) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=dome_uncertain pos={} hive={} tx={} no_world_action={} held=true", pos, ticket.hive(), ticket.tx(), noWorldAction); return false;
        }
        var result = ticket.data().settleSpend(ticket.tx(), success ? HiveSpendJournal.Evidence.SUCCEEDED : HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle dome upgrade " + ticket.tx());
        ticket.data().flushDurably();
        CarnisMod.LOGGER.info("[CarnisEconomy] event=dome_settle pos={} hive={} tx={} success={} world_save_atomic=false", pos, ticket.hive(), ticket.tx(), success);
        return true;
    }
    public static void removed(ServerLevel level, BlockPos pos) {
        if (!(level.getBlockEntity(pos) instanceof NerveDomeCoreBlockEntity dome) || !dome.economicIdentityValid()
                || dome.economicHiveId() == null || dome.economicInstanceId() == null) return;
        try {
            var data = HiveEconomyStore.attachExisting(level); var b = data.block(pos.asLong());
            boolean match = b != null && b.kind() == HiveOwnership.BlockKind.DOME
                    && b.hive().equals(dome.economicHiveId()) && b.instance().equals(dome.economicInstanceId());
            boolean removed = match && data.removeBlock(pos.asLong(), dome.economicInstanceId());
            CarnisMod.LOGGER.info("[CarnisEconomy] event=dome_removed pos={} hive={} instance={} registry_removed={}", pos, dome.economicHiveId(), dome.economicInstanceId(), removed);
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=dome_remove_error pos={} reason={}", pos, failure.toString());
        }
    }
}
