package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** One free birth-star buffer: a durable position claim, not an atomic world save. */
public final class HeartSeedBufferEconomy {
    private HeartSeedBufferEconomy() { }
    private static boolean source(ServerLevel level, PulsingHeartBlockEntity heart, HiveEconomyData data, UUID hive, UUID instance) {
        if (heart == null || heart.isRemoved() || !instance.equals(heart.economicInstanceId())
                || !hive.equals(heart.economicHiveId()) || level.getBlockEntity(heart.getBlockPos()) != heart
                || data.isWriteFailed() || data.hasPendingPromotion(hive)) return false;
        var starter = data.starterForHive(hive);
        return starter != null && starter.hearts().contains(new HiveStarterJournal.HeartOrigin(heart.getBlockPos().asLong(), instance))
                && HiveGameDiagnostics.heart(level, heart.getBlockPos(), data).status() == HiveGameDiagnostics.Status.MATCH;
    }
    private static boolean original(ServerLevel level, BlockPos pos, BlockState expected, HiveEconomyData data, UUID own) {
        if (!level.isInWorldBounds(pos) || !level.hasChunkAt(pos) || expected.hasBlockEntity()
                || !expected.equals(level.getBlockState(pos)) || level.getBlockEntity(pos) != null
                || data.block(pos.asLong()) != null) return false;
        for (Direction direction : Direction.values()) {
            BlockPos nearby = pos.relative(direction);
            if ((own == null ? data.claimsSpendPosition(nearby.asLong()) : data.claimsSpendPositionExcept(nearby.asLong(), own)) || data.claimsPromotionPosition(nearby.asLong())) return false;
        }
        return own == null ? !data.claimsSpendPosition(pos.asLong()) && !data.claimsPromotionPosition(pos.asLong())
                : !data.claimsSpendPositionExcept(pos.asLong(), own) && !data.claimsPromotionPosition(pos.asLong());
    }
    public static boolean seed(ServerLevel level, PulsingHeartBlockEntity heart, BlockPos pos, BlockState old,
                               BlockState replacement, BooleanSupplier validMapping) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (heart == null || pos == null || old == null || replacement == null || validMapping == null) return false;
        var kind = TissueBufferEconomy.kind(replacement); var hive = heart.economicHiveId(); var instance = heart.economicInstanceId();
        if (kind == null || hive == null || instance == null) return false;
        UUID tx = UUID.randomUUID();
        try {
            var data=HiveEconomyStore.attachExisting(level);
            var plan=new HiveSpendJournal.Plan(tx,hive,HiveSpendJournal.Action.HEART_SEED_BUFFER,0L,
                    pos.asLong(),TissueBufferEconomy.expectedInstance(tx,kind),heart.getBlockPos().asLong(),instance);
            if (!source(level,heart,data,hive,instance) || data.hasPendingSpend(hive,plan.action())
                    || !original(level,pos,old,data,null) || !validMapping.getAsBoolean() || !data.mayPrepareSpend(plan)) return false;
            var prepared=data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_seed_prepare heart={} pos={} hive={} tx={} kind={} result={}",heart.getBlockPos(),pos,hive,tx,kind,prepared);
            if (prepared != HiveSpendJournal.Result.APPLIED) return false;
            if (!source(level,heart,data,hive,instance) || !original(level,pos,old,data,tx) || !validMapping.getAsBoolean()) {
                settle(data,tx,false); return false;
            }
            if (!level.setBlockAndUpdate(pos,replacement)) return uncertain(pos,hive,tx,"set_failed");
            if (!level.hasChunkAt(pos) || !replacement.equals(level.getBlockState(pos))
                    || !(level.getBlockEntity(pos) instanceof HiveStructureBlockEntity buffer) || buffer.isRemoved()
                    || !buffer.economicIdentityValid() || buffer.economicHiveId()!=null || data.block(pos.asLong())!=null
                    || !source(level,heart,data,hive,instance)) return uncertain(pos,hive,tx,"world_changed");
            if (!buffer.bindEconomicBuffer(hive,tx)) return uncertain(pos,hive,tx,"identity");
            settle(data,tx,true);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_seed_settle heart={} pos={} hive={} tx={} kind={} cost=0 world_save_atomic=false",heart.getBlockPos(),pos,hive,tx,kind);
            return true;
        } catch (IOException | RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_seed_error pos={} hive={} tx={} reason={} outcome_unknown=true",pos,hive,tx,failure.toString());
            return false;
        }
    }
    private static void settle(HiveEconomyData data, UUID tx, boolean success) {
        var result=data.settleSpend(tx,success?HiveSpendJournal.Evidence.SUCCEEDED:HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT);
        if(result!=HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle heart seed " + tx);
        data.flushDurably();
    }
    private static boolean uncertain(BlockPos pos, UUID hive, UUID tx, String reason) {
        CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_seed_uncertain pos={} hive={} tx={} reason={} held=true world_save_atomic=false",pos,hive,tx,reason);
        return false;
    }
}
