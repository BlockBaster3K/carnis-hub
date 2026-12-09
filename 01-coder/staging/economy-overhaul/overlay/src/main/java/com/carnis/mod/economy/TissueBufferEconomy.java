package com.carnis.mod.economy;

import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.UUID;

/** Proof for buffer blocks created by the paid vein absorption journal. */
public final class TissueBufferEconomy {
    public enum Kind { STONE, SOIL, WOOD, LEAVES, BONE }
    private TissueBufferEconomy() { }
    public static Kind kind(BlockState state) {
        if (state.is(ModBlocks.CALCIFIED_STONE.get())) return Kind.STONE;
        if (state.is(ModBlocks.VEINED_SOIL.get())) return Kind.SOIL;
        if (state.is(ModBlocks.NECROTIC_LOG.get())) return Kind.WOOD;
        if (state.is(ModBlocks.SPORE_MEMBRANE_LEAVES.get())) return Kind.LEAVES;
        if (state.is(ModBlocks.POROUS_BONE_BLOCK.get())) return Kind.BONE;
        return null;
    }
    /** Binds the persisted plan to both transaction and expected block family. */
    public static UUID expectedInstance(UUID tx, Kind kind) {
        return UUID.nameUUIDFromBytes(("carnis:absorbed-buffer:" + tx + ":" + kind.name()).getBytes(StandardCharsets.UTF_8));
    }
    /** Legacy infection/feeding must not mutate a cell reserved by a durable operation. */
    public static boolean legacyMutationAllowed(ServerLevel level, BlockPos pos) {
        if (pos == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)) return false;
        try {
            var data = HiveEconomyStore.attachIfInitialized(level);
            return data == null || !data.isWriteFailed() && !data.claimsSpendPosition(pos.asLong())
                    && !data.claimsPromotionPosition(pos.asLong());
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    /** Only a genuinely unbound buffer may be converted by the legacy fund. */
    public static boolean legacyBufferAllowed(ServerLevel level, BlockPos pos) {
        if (pos == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)
                || kind(level.getBlockState(pos)) == null
                || !(level.getBlockEntity(pos) instanceof HiveStructureBlockEntity buffer) || buffer.isRemoved()
                || !buffer.economicIdentityValid() || buffer.economicHiveId() != null || buffer.economicInstanceId() != null) return false;
        try {
            var data = HiveEconomyStore.attachIfInitialized(level);
            return data == null || !data.isWriteFailed() && data.block(pos.asLong()) == null
                    && !data.claimsSpendPosition(pos.asLong()) && !data.claimsPromotionPosition(pos.asLong());
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    public static boolean legacySoilAllowed(ServerLevel level, BlockPos pos) {
        if (pos == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)
                || !level.getBlockState(pos).is(ModBlocks.VEINED_SOIL.get())
                || !(level.getBlockEntity(pos) instanceof HiveStructureBlockEntity buffer) || buffer.isRemoved()
                || !buffer.economicIdentityValid() || buffer.economicHiveId() != null) return false;
        try {
            var data = HiveEconomyStore.attachIfInitialized(level);
            return data == null || !data.isWriteFailed() && !data.claimsSpendPosition(pos.asLong())
                    && !data.claimsPromotionPosition(pos.asLong());
        } catch (IOException | IllegalStateException failure) { return false; }
    }
    public static UUID owner(ServerLevel level, BlockPos pos) { return ownerForSpend(level, pos, null); }
    public static UUID ownerForSpend(ServerLevel level, BlockPos pos, UUID allowedTx) {
        if (pos == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)) return null;
        Kind kind = kind(level.getBlockState(pos));
        if (kind == null || !(level.getBlockEntity(pos) instanceof HiveStructureBlockEntity buffer) || buffer.isRemoved()
                || !buffer.economicIdentityValid() || buffer.economicHiveId() == null || buffer.economicInstanceId() == null) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(buffer.economicHiveId()) || data.block(pos.asLong()) != null
                    || (allowedTx == null ? data.claimsSpendPosition(pos.asLong()) : data.claimsSpendPositionExcept(pos.asLong(), allowedTx))
                    || data.claimsPromotionBlock(pos.asLong(), buffer.economicInstanceId())) return null;
            var e = data.spend(buffer.economicInstanceId());
            if (e == null || e.state() != HiveSpendJournal.State.COMMITTED) return null;
            var p = e.plan();
            return (HiveSpendJournal.absorbFace(p.action()) != null && HiveSpendJournal.validGrowthReceipt(p.action(), p.cost())
                    || p.action() == HiveSpendJournal.Action.SEED_BUFFER && p.cost() == 5
                    || p.action() == HiveSpendJournal.Action.HEART_SEED_BUFFER && p.cost() == 0) && p.targetPosition() != null
                    && p.targetPosition().longValue() == pos.asLong() && buffer.economicInstanceId().equals(p.transaction())
                    && expectedInstance(p.transaction(), kind).equals(p.targetInstance())
                    && buffer.economicHiveId().equals(p.hive()) ? p.hive() : null;
        } catch (IOException | IllegalStateException failure) { return null; }
    }
}
