package com.carnis.mod.economy;

import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.entity.CerebralNexusEntity;
import com.carnis.mod.block.entity.AbyssalMawBlockEntity;
import com.carnis.mod.block.entity.StomachPoolBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;
import java.util.UUID;

/** Loaded physical proofs for alarm sources, eyes and already-registered defenders. */
public final class HiveAlarmEconomy {
    private HiveAlarmEconomy() { }
    public static UUID heart(ServerLevel level, PulsingHeartBlockEntity heart) {
        if (level == null || heart == null || heart.isRemoved() || !level.hasChunkAt(heart.getBlockPos())
                || level.getBlockEntity(heart.getBlockPos()) != heart) return null;
        return HiveHeartExperiment.checked(level, heart) == null ? null : heart.economicHiveId();
    }
    public static UUID nexus(ServerLevel level, CerebralNexusEntity nexus) {
        if (level == null || nexus == null || !nexus.isAlive() || nexus.isRemoved()
                || level.getEntity(nexus.getUUID()) != nexus || !nexus.economicIdentityValid() || nexus.economicHiveId() == null) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            var result = HiveGameDiagnostics.nexus(level, nexus.getUUID(), data);
            return result.status() == HiveGameDiagnostics.Status.MATCH && !data.hasPendingPromotion(nexus.economicHiveId())
                    ? nexus.economicHiveId() : null;
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    public static UUID member(ServerLevel level, LivingEntity mob) {
        return level == null || mob == null || !mob.isAlive() || mob.isRemoved() ? null : HiveFocusGame.memberHive(level, mob);
    }
    /** Single-block organ sources only. Held positions cannot signal during partial builds/upgrades. */
    public static HiveOwnership.BlockBinding organ(ServerLevel level, BlockPos pos) {
        if (level == null || pos == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)) return null;
        var state = level.getBlockState(pos); HiveOwnership.BlockBinding b;
        if (state.is(ModBlocks.NERVE_PILLAR.get())) b = PillarEconomy.binding(level, pos);
        else if (state.is(ModBlocks.SPORE_BLOOMER.get())) b = BloomerEconomy.binding(level, pos);
        else if (state.is(ModBlocks.STOMACH_POOL.get()) && level.getBlockEntity(pos) instanceof StomachPoolBlockEntity
                && !(level.getBlockEntity(pos) instanceof AbyssalMawBlockEntity)
                || state.is(ModBlocks.ABYSSAL_MAW.get()) && level.getBlockEntity(pos) instanceof AbyssalMawBlockEntity)
            b = BasinEconomy.binding(level, pos);
        else return null;
        if (b == null || b.position() != pos.asLong()) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            return !data.isWriteFailed() && !data.hasPendingPromotion(b.hive())
                    && !data.claimsSpendPosition(pos.asLong()) && !data.claimsPromotionPosition(pos.asLong()) ? b : null;
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    /** Distinguish a pool and its upgraded maw even if an old identity was copied. */
    public record OrganSource(HiveOwnership.BlockBinding binding, boolean maw, Object physicalEntity) { }
    public static OrganSource organSource(ServerLevel level, BlockPos pos) {
        var binding = organ(level, pos);
        return binding == null ? null : new OrganSource(binding, level.getBlockState(pos).is(ModBlocks.ABYSSAL_MAW.get()), level.getBlockEntity(pos));
    }
    public static boolean organMatches(ServerLevel level, BlockPos pos, OrganSource expected) {
        if (expected == null) return false;
        var current = organSource(level, pos);
        return current != null && expected.binding().equals(current.binding()) && expected.maw() == current.maw()
                && expected.physicalEntity() == current.physicalEntity();
    }

    public static boolean eyeMatches(ServerLevel level, BlockPos pos, UUID hive, UUID instance) {
        if (level == null || pos == null || hive == null || instance == null) return false;
        var eye = EyeEconomy.binding(level, pos);
        return eye != null && hive.equals(eye.hive()) && instance.equals(eye.instance());
    }
}
