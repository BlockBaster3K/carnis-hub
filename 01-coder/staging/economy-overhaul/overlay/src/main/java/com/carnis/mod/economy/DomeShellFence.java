package com.carnis.mod.economy;

import com.carnis.mod.block.FleshVeinsBlock;
import com.carnis.mod.block.entity.FleshVeinsBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.util.Objects;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** Protect dome shell placement; physical snapshots are transient and do not replace durable claims. */
public final class DomeShellFence {
    public record Snapshot(BlockPos pos, BlockState state, FleshVeinsBlockEntity vein, UUID hive, UUID instance) { }
    private record Suppression(ServerLevel level, BlockPos core, Suppression previous) { }
    private static final ThreadLocal<Suppression> SUPPRESSED = new ThreadLocal<>();
    private DomeShellFence() { }
    private static boolean loaded(ServerLevel level, BlockPos pos) {
        return level != null && pos != null && level.isInWorldBounds(pos) && level.hasChunkAt(pos);
    }
    /** Suppress only this automatic onPlace ring; restore nested scopes even on an exception. */
    public static boolean withManualShells(ServerLevel level, BlockPos core, BooleanSupplier action) {
        Objects.requireNonNull(level); Objects.requireNonNull(core); Objects.requireNonNull(action);
        var previous=SUPPRESSED.get(); SUPPRESSED.set(new Suppression(level,core.immutable(),previous));
        try { return action.getAsBoolean(); }
        finally { if (previous == null) SUPPRESSED.remove(); else SUPPRESSED.set(previous); }
    }
    public static boolean autoSuppressed(ServerLevel level, BlockPos core) {
        for (var s=SUPPRESSED.get(); s != null; s=s.previous())
            if (s.level() == level && s.core().equals(core)) return true;
        return false;
    }
    /** Unjournaled player/legacy placement may replace only safe air or unbound legacy veins. */
    public static boolean legacyAllowed(ServerLevel level, BlockPos cell) {
        if (!loaded(level,cell) || !DestructionFence.allowed(level,cell)) return false;
        var state=level.getBlockState(cell);
        if (state.isAir()) return !state.hasBlockEntity() && level.getBlockEntity(cell) == null;
        return FleshVeinsBlock.isVein(state) && VeinGrowthEconomy.legacyVeinAllowed(level,cell);
    }
    /** Null = forbidden; accepted legacy veins are not a proof of provenance. */
    public static Snapshot capture(ServerLevel level, BlockPos cell, UUID hive, UUID ownTx) {
        if (!loaded(level,cell) || hive == null) return null;
        try {
            var data=HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive) || data.block(cell.asLong()) != null
                    || data.claimsPromotionPosition(cell.asLong())
                    || (ownTx == null ? data.claimsSpendPosition(cell.asLong()) : data.claimsSpendPositionExcept(cell.asLong(),ownTx))) return null;
            // Replacement can synchronously update neighbours. Do not interfere with another hold.
            for (Direction direction : Direction.values()) {
                var adjacent = cell.relative(direction);
                if (level.isInWorldBounds(adjacent) && (data.claimsPromotionPosition(adjacent.asLong())
                        || (ownTx == null ? data.claimsSpendPosition(adjacent.asLong())
                                           : data.claimsSpendPositionExcept(adjacent.asLong(), ownTx)))) return null;
            }
            if (ownTx != null) {
                var e=data.spend(ownTx);
                if (e == null || e.state() != HiveSpendJournal.State.HELD || e.plan().action() != HiveSpendJournal.Action.UPGRADE_DOME
                        || !hive.equals(e.plan().hive())) return null;
                boolean claimed=false; for (long p:HiveSpendJournal.positions(e.plan())) if (p == cell.asLong()) claimed=true;
                if (!claimed) return null;
            }
            var state=level.getBlockState(cell);
            if (state.isAir()) return !state.hasBlockEntity() && level.getBlockEntity(cell) == null
                    ? new Snapshot(cell.immutable(),state,null,null,null) : null;
            if (!FleshVeinsBlock.isVein(state) || !(level.getBlockEntity(cell) instanceof FleshVeinsBlockEntity vein)
                    || vein.isRemoved() || !vein.economicIdentityValid()) return null;
            UUID owner=vein.economicHiveId(), instance=vein.economicInstanceId();
            if (owner != null) {
                if (instance == null || !hive.equals(owner) || !owner.equals(VeinGrowthEconomy.ownerForSpend(level,cell,ownTx))) return null;
            } else if (instance != null) return null;
            return new Snapshot(cell.immutable(),state,vein,owner,instance);
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    public static boolean same(ServerLevel level, Snapshot expected, UUID hive, UUID ownTx) {
        if (expected == null) return false;
        var current=capture(level,expected.pos(),hive,ownTx);
        return current != null && expected.state().equals(current.state()) && expected.vein() == current.vein()
                && Objects.equals(expected.hive(),current.hive()) && Objects.equals(expected.instance(),current.instance());
    }
}
