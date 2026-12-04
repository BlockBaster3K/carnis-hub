package com.carnis.mod.economy;

import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.entity.CerebralNexusEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import java.util.Objects;
import java.util.UUID;
import static com.carnis.mod.economy.PromotionEvidence.Observation;

/**
 * Loaded-only diagnostic of a promotion's LIVE objects, not durable evidence.
 * Never pass its result directly to journal settlement: independent chunk,
 * entity and ledger saves may still describe different earlier states.
 */
public final class HivePromotionObserver {
    public enum LivePattern { TRANSFORMED, ORIGINAL_ONLY, UNKNOWN }
    public record Snapshot(Observation parent, Observation first, Observation second, Observation nexus) {
        public LivePattern livePattern() {
            return switch (PromotionEvidence.classify(parent, first, second, nexus)) {
                case TRANSFORMED -> LivePattern.TRANSFORMED;
                case ORIGINAL_ONLY -> LivePattern.ORIGINAL_ONLY;
                case UNKNOWN -> LivePattern.UNKNOWN;
            };
        }
    }
    private HivePromotionObserver() { }
    public static Snapshot observe(ServerLevel level, HivePromotionJournal.Plan plan) {
        Objects.requireNonNull(level); Objects.requireNonNull(plan);
        if (!level.getServer().isSameThread()) throw new IllegalStateException("observation outside server thread");
        return new Snapshot(heart(level, plan.parentPosition(), plan.parentInstance(), plan.hive()),
                heart(level, plan.firstPosition(), plan.firstInstance(), plan.hive()),
                heart(level, plan.secondPosition(), plan.secondInstance(), plan.hive()),
                nexus(level, plan.nexus(), plan.hive()));
    }
    private static Observation heart(ServerLevel level, long packed, UUID instance, UUID hive) {
        BlockPos pos = BlockPos.of(packed);
        if (!level.isInWorldBounds(pos)) return Observation.CONFLICT;
        if (!level.hasChunkAt(pos)) return Observation.UNKNOWN;
        if (!level.getBlockState(pos).is(ModBlocks.PULSING_HEART.get())) return Observation.ABSENT_CONFIRMED;
        if (!(level.getBlockEntity(pos) instanceof PulsingHeartBlockEntity heart) || heart.isRemoved()
                || !heart.economicIdentityValid()) return Observation.CONFLICT;
        return instance.equals(heart.economicInstanceId()) && hive.equals(heart.economicHiveId())
                ? Observation.MATCH : Observation.CONFLICT;
    }
    private static Observation nexus(ServerLevel level, UUID id, UUID hive) {
        var entity = level.getEntity(id);
        // A null lookup is not proof of absence: it may be in an unloaded chunk.
        if (entity == null) return Observation.UNKNOWN;
        if (!(entity instanceof CerebralNexusEntity nexus) || !nexus.isAlive() || nexus.isRemoved()
                || !nexus.economicIdentityValid()) return Observation.CONFLICT;
        return hive.equals(nexus.economicHiveId()) ? Observation.MATCH : Observation.CONFLICT;
    }
}
