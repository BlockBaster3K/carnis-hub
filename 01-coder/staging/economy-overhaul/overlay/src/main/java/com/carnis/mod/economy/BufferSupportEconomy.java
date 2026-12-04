package com.carnis.mod.economy;

import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.util.Objects;
import java.util.UUID;

/** Live proof for the five economically identified tissue-buffer families. */
public final class BufferSupportEconomy {
    public record Snapshot(BlockPos pos, HiveStructureBlockEntity entity, BlockState state, UUID hive, UUID instance) { }
    private BufferSupportEconomy() { }
    /** Unbound legacy is allowed without claiming ownership. Null means unsafe or unavailable. */
    public static Snapshot capture(ServerLevel level, BlockPos pos, UUID builderHive, UUID ownTx) {
        if (level == null || pos == null || builderHive == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)
                || TissueBufferEconomy.kind(level.getBlockState(pos)) == null
                || !(level.getBlockEntity(pos) instanceof HiveStructureBlockEntity buffer)
                || buffer.isRemoved() || !buffer.economicIdentityValid()) return null;
        try {
            var data=HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(builderHive) || data.block(pos.asLong()) != null
                    || data.claimsPromotionPosition(pos.asLong())
                    || (ownTx == null ? data.claimsSpendPosition(pos.asLong()) : data.claimsSpendPositionExcept(pos.asLong(),ownTx))) return null;
            if (ownTx != null) {
                var entry=data.spend(ownTx);
                if (entry == null || entry.state() != HiveSpendJournal.State.HELD || !builderHive.equals(entry.plan().hive())) return null;
                boolean claimed=false;
                for (long cell : HiveSpendJournal.positions(entry.plan())) if (cell == pos.asLong()) claimed=true;
                if (!claimed) return null;
            }
            UUID owner=buffer.economicHiveId(), instance=buffer.economicInstanceId();
            if (owner != null) {
                if (instance == null || !builderHive.equals(owner)
                        || !owner.equals(TissueBufferEconomy.ownerForSpend(level,pos,ownTx))) return null;
            } else if (instance != null) return null;
            return new Snapshot(pos.immutable(),buffer,level.getBlockState(pos),owner,instance);
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    public static boolean same(ServerLevel level, Snapshot original, UUID hive, UUID ownTx) {
        if (original == null) return false;
        var now=capture(level,original.pos(),hive,ownTx);
        return now != null && now.entity() == original.entity() && now.state().equals(original.state())
                && Objects.equals(now.hive(),original.hive()) && Objects.equals(now.instance(),original.instance());
    }
}
