package com.carnis.mod.economy;

import com.carnis.mod.block.entity.SentinelBeaconBlockEntity;
import com.carnis.mod.block.entity.ThornWhipBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.util.Objects;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** Transient checks for sequential construction; durable claims do not make chunk writes atomic. */
public final class VerticalBuildFence {
    private record Suppression(ServerLevel level, BlockPos base, Suppression previous) { }
    private static final ThreadLocal<Suppression> SUPPRESSED = new ThreadLocal<>();
    private VerticalBuildFence() { }
    public static boolean withManualWhipTip(ServerLevel level, BlockPos base, BooleanSupplier action) {
        Objects.requireNonNull(level); Objects.requireNonNull(base); Objects.requireNonNull(action);
        var previous=SUPPRESSED.get(); SUPPRESSED.set(new Suppression(level,base.immutable(),previous));
        try { return action.getAsBoolean(); }
        finally { if (previous == null) SUPPRESSED.remove(); else SUPPRESSED.set(previous); }
    }
    public static boolean whipTipSuppressed(ServerLevel level, BlockPos base) {
        for (var s=SUPPRESSED.get(); s != null; s=s.previous())
            if (s.level() == level && s.base().equals(base)) return true;
        return false;
    }
    private static boolean loaded(ServerLevel level, BlockPos pos) {
        return level != null && pos != null && level.isInWorldBounds(pos) && level.hasChunkAt(pos);
    }
    public static boolean legacyWhipTipAllowed(ServerLevel level, BlockPos base) {
        if (!loaded(level,base) || !level.getBlockState(base).is(ModBlocks.THORN_WHIP.get())) return false;
        var tip=base.above();
        return loaded(level,tip) && DestructionFence.allowed(level,tip) && level.getBlockState(tip).isAir()
                && !level.getBlockState(tip).hasBlockEntity() && level.getBlockEntity(tip) == null;
    }
    public static final class Session {
        private final ServerLevel level; private final HiveEconomyData data; private final BlockPos support;
        private final UUID hive; private final HiveSpendJournal.Action action; private final BlockState[] before, placed;
        private final Object[] entities; private int progress;
        private Session(ServerLevel level, HiveEconomyData data, BlockPos support, UUID hive, HiveSpendJournal.Action action, int count) {
            this.level=level; this.data=data; this.support=support.immutable(); this.hive=hive; this.action=action;
            before=new BlockState[count]; placed=new BlockState[count]; entities=new Object[count];
        }
        private BlockPos cell(int index) { return support.offset(0,index+1,0); }
        private int organIndex() { return action == HiveSpendJournal.Action.BUILD_WHIP ? 0 : before.length-1; }
    }
    private static boolean noOtherClaims(Session s, BlockPos cell, UUID ownTx) {
        if (!loaded(s.level,cell) || s.data.isWriteFailed() || s.data.hasPendingPromotion(s.hive)
                || s.data.claimsPromotionPosition(cell.asLong())
                || (ownTx == null ? s.data.claimsSpendPosition(cell.asLong()) : s.data.claimsSpendPositionExcept(cell.asLong(),ownTx))) return false;
        for (Direction d:Direction.values()) {
            var adjacent=cell.relative(d);
            if (s.level.isInWorldBounds(adjacent) && (s.data.claimsPromotionPosition(adjacent.asLong())
                    || (ownTx == null ? s.data.claimsSpendPosition(adjacent.asLong()) : s.data.claimsSpendPositionExcept(adjacent.asLong(),ownTx)))) return false;
        }
        return true;
    }
    private static boolean ownsClaim(Session s, UUID tx) {
        if (tx == null) return true;
        var entry=s.data.spend(tx);
        if (entry == null || entry.state() != HiveSpendJournal.State.HELD || entry.plan().action() != s.action
                || !s.hive.equals(entry.plan().hive()) || entry.plan().targetPosition() == null
                || entry.plan().targetPosition().longValue() != s.support.asLong()) return false;
        for (int i=0; i<s.before.length; i++) {
            boolean found=false; for (long p:HiveSpendJournal.positions(entry.plan())) if (p==s.cell(i).asLong()) found=true;
            if (!found) return false;
        }
        return true;
    }
    public static Session capture(ServerLevel level, HiveEconomyData data, BlockPos support, UUID hive, HiveSpendJournal.Action action) {
        if (level == null || data == null || support == null || hive == null
                || (action != HiveSpendJournal.Action.BUILD_WHIP && action != HiveSpendJournal.Action.BUILD_SPIRE)) return null;
        var s=new Session(level,data,support,hive,action,action == HiveSpendJournal.Action.BUILD_WHIP ? 2 : 3);
        for (int i=0;i<s.before.length;i++) {
            var cell=s.cell(i);
            if (!noOtherClaims(s,cell,null) || data.block(cell.asLong()) != null) return null;
            var state=level.getBlockState(cell);
            if (!state.isAir() || state.hasBlockEntity() || level.getBlockEntity(cell) != null) return null;
            s.before[i]=state;
        }
        return s;
    }
    private static boolean expectedType(Session s, int i, BlockState state) {
        if (s.action == HiveSpendJournal.Action.BUILD_WHIP)
            return state.is(i == 0 ? ModBlocks.THORN_WHIP.get() : ModBlocks.THORN_WHIP_TIP.get());
        return state.is(i == 2 ? ModBlocks.SENTINEL_SPIRE.get() : ModBlocks.SPIRE_FLESH.get());
    }
    private static boolean validOrgan(Object entity, HiveSpendJournal.Action action, UUID hive, UUID instance, boolean bound) {
        if (action == HiveSpendJournal.Action.BUILD_WHIP && entity instanceof ThornWhipBlockEntity e)
            return !e.isRemoved() && e.economicIdentityValid() && (bound ? hive.equals(e.economicHiveId()) && instance.equals(e.economicInstanceId())
                    : e.economicHiveId() == null && e.economicInstanceId() == null);
        if (action == HiveSpendJournal.Action.BUILD_SPIRE && entity instanceof SentinelBeaconBlockEntity e)
            return !e.isRemoved() && e.economicIdentityValid() && (bound ? hive.equals(e.economicHiveId()) && instance.equals(e.economicInstanceId())
                    : e.economicHiveId() == null && e.economicInstanceId() == null);
        return false;
    }
    private static boolean intact(Session s, UUID tx, boolean bound, UUID instance, int skip) {
        if (s == null || !ownsClaim(s,tx)) return false;
        for (int i=0;i<s.before.length;i++) {
            if (i == skip) continue;
            var pos=s.cell(i);
            if (!noOtherClaims(s,pos,tx) || (s.data.block(pos.asLong()) != null && !(bound && i==s.organIndex()))) return false;
            var state=s.level.getBlockState(pos); var entity=s.level.getBlockEntity(pos);
            if (i < s.progress) {
                if (!s.placed[i].equals(state) || entity != s.entities[i]
                        || (i == s.organIndex() ? !validOrgan(entity,s.action,s.hive,instance,bound) : entity != null)) return false;
            } else if (!s.before[i].equals(state) || !state.isAir() || state.hasBlockEntity() || entity != null) return false;
        }
        return true;
    }
    public static boolean initial(Session s, UUID tx) { return s != null && s.progress == 0 && intact(s,tx,false,null,-1); }
    public static boolean canPlace(Session s, UUID tx, int part) {
        return s != null && part >= 1 && part <= s.before.length && s.progress == part-1 && intact(s,tx,false,null,-1);
    }
    /** Only call after placing the indicated part; do not record an ambiguous callback result. */
    public static boolean accept(Session s, UUID tx, int part) {
        if (s == null || part < 1 || part > s.before.length || s.progress != part-1 || !intact(s,tx,false,null,part-1)) return false;
        int i=part-1; var pos=s.cell(i);
        if (!noOtherClaims(s,pos,tx) || s.data.block(pos.asLong()) != null) return false;
        var state=s.level.getBlockState(pos); var entity=s.level.getBlockEntity(pos);
        if (!expectedType(s,i,state) || (i == s.organIndex() ? !validOrgan(entity,s.action,s.hive,null,false) : entity != null)) return false;
        s.placed[i]=state; s.entities[i]=entity; s.progress++; return true;
    }
    public static boolean complete(Session s, UUID tx, boolean bound, UUID instance) {
        return s != null && s.progress == s.before.length && (!bound || instance != null) && intact(s,tx,bound,instance,-1);
    }
    public static Object organ(Session s) { return s == null ? null : s.entities[s.organIndex()]; }
}
