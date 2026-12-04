package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.NervePillarBlockEntity;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import java.io.IOException;
import java.util.UUID;

/** Ownership of one physical pillar; never infer a hive from proximity. */
public final class PillarEconomy {
    private PillarEconomy() { }
    private static NervePillarBlockEntity node(ServerLevel level, BlockPos pos) {
        if (!level.hasChunkAt(pos) || !level.getBlockState(pos).is(ModBlocks.NERVE_PILLAR.get())) return null;
        if (!(level.getBlockEntity(pos) instanceof NervePillarBlockEntity pillar) || pillar.isRemoved()
                || !pillar.economicIdentityValid()) return null;
        return pillar;
    }
    public static HiveOwnership.BlockBinding binding(ServerLevel level, BlockPos pos) {
        var pillar = node(level, pos); if (pillar == null) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level); if (data.isWriteFailed()) return null;
            var b = data.block(pos.asLong());
            return b != null && b.kind() == HiveOwnership.BlockKind.PILLAR && !data.hasPendingPromotion(b.hive())
                    && b.hive().equals(pillar.economicHiveId()) && b.instance().equals(pillar.economicInstanceId()) ? b : null;
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    public static boolean bindFromHeart(ServerLevel level, BlockPos pos, PulsingHeartBlockEntity heart, UUID plannedInstance) {
        if (plannedInstance == null || heart.economicHiveId() == null || HiveHeartExperiment.checked(level, heart) == null) return false;
        var pillar = node(level, pos); if (pillar == null) return false;
        UUID hive = heart.economicHiveId();
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive)) return false;
            var old = data.block(pos.asLong());
            if (old != null) return old.kind() == HiveOwnership.BlockKind.PILLAR && old.hive().equals(hive)
                    && old.instance().equals(plannedInstance) && hive.equals(pillar.economicHiveId())
                    && plannedInstance.equals(pillar.economicInstanceId());
            if (pillar.economicHiveId() != null) return false;
            if (!data.bindBlock(pos.asLong(), plannedInstance, hive, HiveOwnership.BlockKind.PILLAR)) return false;
            boolean ok = pillar.bindEconomicIdentity(hive, plannedInstance);
            if (!ok && !data.removeBlock(pos.asLong(), plannedInstance)) throw new IllegalStateException("cannot undo pillar index");
            CarnisMod.LOGGER.info("[CarnisEconomy] event=pillar_bind pos={} hive={} instance={} success={}", pos, hive, plannedInstance, ok);
            return ok;
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=pillar_bind_error pos={} hive={} reason={}", pos, hive, failure.toString()); return false;
        }
    }
    /** Only a matching old block entity may remove its index entry. */
    public static void removed(ServerLevel level, BlockPos pos) {
        if (!(level.getBlockEntity(pos) instanceof NervePillarBlockEntity pillar) || !pillar.economicIdentityValid()
                || pillar.economicHiveId() == null || pillar.economicInstanceId() == null) return;
        try {
            var data = HiveEconomyStore.attachExisting(level); var b = data.block(pos.asLong());
            boolean match = b != null && b.kind() == HiveOwnership.BlockKind.PILLAR
                    && b.hive().equals(pillar.economicHiveId()) && b.instance().equals(pillar.economicInstanceId());
            boolean removed = match && data.removeBlock(pos.asLong(), pillar.economicInstanceId());
            CarnisMod.LOGGER.info("[CarnisEconomy] event=pillar_removed pos={} hive={} instance={} registry_removed={}",
                    pos, pillar.economicHiveId(), pillar.economicInstanceId(), removed);
        } catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=pillar_remove_error pos={} reason={}", pos, failure.toString());
        }
    }
}
