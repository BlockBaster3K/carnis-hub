package com.carnis.mod.economy;

import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.util.UUID;

/** Live support proof for the selected organ builders, not a persistent ownership migration. */
public final class FleshSupportEconomy {
    public record Snapshot(BlockPos pos, FleshTransitionBlockEntity entity, BlockState state, UUID hive, UUID instance) { }
    private FleshSupportEconomy() { }

    /** Null means not usable: foreign, corrupt, claimed, unverified or unavailable. */
    public static Snapshot capture(ServerLevel level, BlockPos pos, UUID builderHive, UUID ownTx) {
        return capture(level, pos, builderHive, ownTx, false);
    }
    /** Includes the two hardened flesh variants used as side supports by barricades. */
    public static Snapshot captureAnyFlesh(ServerLevel level, BlockPos pos, UUID builderHive, UUID ownTx) {
        return capture(level, pos, builderHive, ownTx, true);
    }
    private static Snapshot capture(ServerLevel level, BlockPos pos, UUID builderHive, UUID ownTx, boolean anyFlesh) {
        if (level == null || pos == null || builderHive == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)
                || (anyFlesh ? ReinfectBufferEconomy.kind(level.getBlockState(pos)) == null
                             : !level.getBlockState(pos).is(ModBlocks.LIVING_FLESH.get()))
                || !(level.getBlockEntity(pos) instanceof FleshTransitionBlockEntity flesh)
                || flesh.isRemoved() || !flesh.economicIdentityValid()) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(builderHive) || data.block(pos.asLong()) != null
                    || data.claimsPromotionPosition(pos.asLong())) return null;
            if (ownTx == null ? data.claimsSpendPosition(pos.asLong()) : data.claimsSpendPositionExcept(pos.asLong(), ownTx)) return null;
            if (ownTx != null) {
                var e = data.spend(ownTx);
                if (e == null || e.state() != HiveSpendJournal.State.HELD || !builderHive.equals(e.plan().hive())) return null;
                boolean claimsSupport = false;
                for (long cell : HiveSpendJournal.positions(e.plan())) if (cell == pos.asLong()) claimsSupport = true;
                if (!claimsSupport) return null;
            }
            UUID owner = flesh.economicHiveId(), instance = flesh.economicInstanceId();
            if (owner != null) {
                if (instance == null || !builderHive.equals(owner)
                        || !owner.equals(SeedFleshEconomy.ownerForSpend(level, pos, ownTx))) return null;
            } else if (instance != null) return null;
            return new Snapshot(pos.immutable(), flesh, level.getBlockState(pos), owner, instance);
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    public static boolean same(ServerLevel level, Snapshot original, UUID builderHive, UUID ownTx) {
        if (original == null) return false;
        return same(level, original, builderHive, ownTx, false);
    }
    public static boolean sameAnyFlesh(ServerLevel level, Snapshot original, UUID builderHive, UUID ownTx) {
        return same(level, original, builderHive, ownTx, true);
    }
    private static boolean same(ServerLevel level, Snapshot original, UUID builderHive, UUID ownTx, boolean anyFlesh) {
        if (original == null) return false;
        var now = capture(level, original.pos(), builderHive, ownTx, anyFlesh);
        return now != null && now.entity() == original.entity() && now.state().equals(original.state())
                && java.util.Objects.equals(now.hive(), original.hive()) && java.util.Objects.equals(now.instance(), original.instance());
    }
}
