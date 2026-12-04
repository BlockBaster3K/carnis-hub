package com.carnis.mod.economy;

import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.entity.CerebralNexusEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import java.util.Objects;
import java.util.UUID;

/** Read-only, loaded-only diagnostics. A missing entity is never proof of deletion. */
public final class HiveGameDiagnostics {
    public enum Status { MATCH, UNLOADED_OR_ABSENT, NOT_INDEXED, INVALID, CONFLICT, WRONG_KIND, OUT_OF_WORLD, QUARANTINED }
    public record Snapshot(Status status, UUID hive, UUID instance, long available, long held, long reserve) { }
    private HiveGameDiagnostics() { }
    private static Snapshot result(Status status, UUID hive, UUID instance, HiveEconomyData data) {
        return hive == null ? new Snapshot(status, null, instance, 0, 0, 0)
                : new Snapshot(status, hive, instance, data.available(hive), data.held(hive), data.reserve(hive));
    }
    public static Snapshot heart(ServerLevel level, BlockPos pos, HiveEconomyData data) {
        Objects.requireNonNull(level); Objects.requireNonNull(pos); Objects.requireNonNull(data);
        if (!level.getServer().isSameThread()) throw new IllegalStateException("diagnostics outside server thread");
        if (data.isWriteFailed()) return result(Status.QUARANTINED, null, null, data);
        if (!level.isInWorldBounds(pos)) return result(Status.OUT_OF_WORLD, null, null, data);
        var b = data.block(pos.asLong());
        if (b == null) return result(Status.NOT_INDEXED, null, null, data);
        if (b.kind() != HiveOwnership.BlockKind.HEART) return result(Status.WRONG_KIND, b.hive(), b.instance(), data);
        if (!level.hasChunkAt(pos)) return result(Status.UNLOADED_OR_ABSENT, b.hive(), b.instance(), data);
        if (!level.getBlockState(pos).is(ModBlocks.PULSING_HEART.get())
                || !(level.getBlockEntity(pos) instanceof PulsingHeartBlockEntity heart) || heart.isRemoved())
            return result(Status.CONFLICT, b.hive(), b.instance(), data);
        if (!heart.economicIdentityValid()) return result(Status.INVALID, b.hive(), b.instance(), data);
        if (!b.hive().equals(heart.economicHiveId()) || !b.instance().equals(heart.economicInstanceId()))
            return result(Status.CONFLICT, b.hive(), b.instance(), data);
        return result(Status.MATCH, b.hive(), b.instance(), data);
    }
    public static Snapshot nexus(ServerLevel level, UUID id, HiveEconomyData data) {
        Objects.requireNonNull(level); Objects.requireNonNull(id); Objects.requireNonNull(data);
        if (!level.getServer().isSameThread()) throw new IllegalStateException("diagnostics outside server thread");
        if (data.isWriteFailed()) return result(Status.QUARANTINED, null, null, data);
        var b = data.entity(id);
        if (b == null) return result(Status.NOT_INDEXED, null, id, data);
        if (b.kind() != HiveOwnership.EntityKind.NEXUS) return result(Status.WRONG_KIND, b.hive(), id, data);
        var entity = level.getEntity(id);
        if (entity == null) return result(Status.UNLOADED_OR_ABSENT, b.hive(), id, data);
        if (!(entity instanceof CerebralNexusEntity nexus) || !nexus.isAlive() || nexus.isRemoved())
            return result(Status.CONFLICT, b.hive(), id, data);
        if (!nexus.economicIdentityValid()) return result(Status.INVALID, b.hive(), id, data);
        if (!b.hive().equals(nexus.economicHiveId())) return result(Status.CONFLICT, b.hive(), id, data);
        return result(Status.MATCH, b.hive(), id, data);
    }
}
