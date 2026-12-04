package com.carnis.mod.economy;

import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.entity.CerebralNexusEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import java.util.Objects;
import java.util.UUID;

/**
 * Explicit, loaded-only registration of already-bound game objects.
 * Does not guess owners, create identities or load chunks; not registered to
 * any event. Callers must coordinate object and ledger saves before activation.
 */
public final class HiveGameBindings {
    public enum Result { REGISTERED, UNAVAILABLE, UNBOUND, INVALID, UNKNOWN_HIVE, CONFLICT }
    private HiveGameBindings() { }

    public static Result registerHeart(ServerLevel level, BlockPos pos, HiveEconomyData economy) {
        Objects.requireNonNull(level); Objects.requireNonNull(pos); Objects.requireNonNull(economy);
        if (!level.getServer().isSameThread()) throw new IllegalStateException("binding outside server thread");
        if (!level.hasChunkAt(pos) || !level.getBlockState(pos).is(ModBlocks.PULSING_HEART.get())
                || !(level.getBlockEntity(pos) instanceof PulsingHeartBlockEntity heart) || heart.isRemoved())
            return Result.UNAVAILABLE;
        if (!heart.economicIdentityValid()) return Result.INVALID;
        UUID hive = heart.economicHiveId(), instance = heart.economicInstanceId();
        if (hive == null || instance == null) return Result.UNBOUND;
        if (!economy.hasHive(hive)) return Result.UNKNOWN_HIVE;
        return economy.bindBlock(pos.asLong(), instance, hive, HiveOwnership.BlockKind.HEART)
                ? Result.REGISTERED : Result.CONFLICT;
    }
    public static Result registerNexus(ServerLevel level, UUID id, HiveEconomyData economy) {
        Objects.requireNonNull(level); Objects.requireNonNull(id); Objects.requireNonNull(economy);
        if (!level.getServer().isSameThread()) throw new IllegalStateException("binding outside server thread");
        if (!(level.getEntity(id) instanceof CerebralNexusEntity nexus) || !nexus.isAlive() || nexus.isRemoved())
            return Result.UNAVAILABLE;
        if (!nexus.economicIdentityValid()) return Result.INVALID;
        UUID hive = nexus.economicHiveId();
        if (hive == null) return Result.UNBOUND;
        if (!economy.hasHive(hive)) return Result.UNKNOWN_HIVE;
        return economy.bindEntity(id, hive, HiveOwnership.EntityKind.NEXUS) ? Result.REGISTERED : Result.CONFLICT;
    }
}
