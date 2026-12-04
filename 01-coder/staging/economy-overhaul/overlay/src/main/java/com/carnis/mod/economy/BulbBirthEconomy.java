package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.FleshBulbBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.UUID;

/** Experimental bound bulb hatch. Chunk/entity saves are not atomic with the spend journal. */
public final class BulbBirthEconomy {
    public enum Outcome { BLOCKED, UNCERTAIN, HATCHED }
    private BulbBirthEconomy() { }

    /** Stable v1 derivation: never change without a snapshot version migration. */
    public static UUID childId(UUID tx, int index) {
        if (index < 0 || index > 1) throw new IllegalArgumentException("invalid child index");
        return UUID.nameUUIDFromBytes(("carnis:bulb-birth:v1:" + tx + ":" + index).getBytes(StandardCharsets.UTF_8));
    }

    /** candidates must be freshly created and not inserted; no world effect before the durable hold. */
    public static Outcome hatch(ServerLevel level, BlockPos pos, FleshBulbBlockEntity bulb, List<? extends LivingEntity> candidates) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        if (bulb == null || candidates == null || candidates.isEmpty() || candidates.size() > 2
                || !level.hasChunkAt(pos) || level.getBlockEntity(pos) != bulb || bulb.isRemoved()
                || !level.getBlockState(pos).is(ModBlocks.FLESH_BULB.get()) || !bulb.economicIdentityValid()
                || bulb.economicHiveId() == null || bulb.economicInstanceId() == null) return Outcome.BLOCKED;
        UUID hive = bulb.economicHiveId(), instance = bulb.economicInstanceId();
        final HiveEconomyData data;
        try { data = HiveEconomyStore.attachExisting(level); }
        catch (IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_birth_blocked pos={} reason={}", pos, failure.toString()); return Outcome.BLOCKED;
        }
        var source = data.block(pos.asLong());
        if (data.isWriteFailed() || data.claimsSpendPosition(pos.asLong()) || data.claimsPromotionPosition(pos.asLong())
                || source == null || source.kind() != HiveOwnership.BlockKind.ORGAN || !hive.equals(source.hive())
                || !instance.equals(source.instance()) || data.hasPendingSpend(hive, HiveSpendJournal.Action.BULB_BIRTH)
                || data.hasConsumedBulb(instance)) return Outcome.BLOCKED;
        if (data.available(hive) < 25 || data.available(hive) - 25 < data.reserve(hive)) return Outcome.BLOCKED;
        int count = candidates.size() == 2 && data.available(hive) >= 50 && data.available(hive) - 50 >= data.reserve(hive) ? 2 : 1;
        UUID tx = UUID.randomUUID();
        for (int i = 0; i < count; i++) {
            LivingEntity child = candidates.get(i);
            if (child == null || !child.isAlive() || child.isRemoved() || i > 0 && child == candidates.get(0)
                    || level.getEntity(child.getUUID()) != null || data.entity(child.getUUID()) != null) return Outcome.BLOCKED;
            var identity = HiveNodeIdentity.readEntity(child.getPersistentData(), child.getUUID());
            if (!identity.isValid() || identity.isBound()) return Outcome.BLOCKED;
            UUID planned = childId(tx, i);
            if (level.getEntity(planned) != null || data.entity(planned) != null) return Outcome.BLOCKED;
            child.setUUID(planned);
        }
        var plan = new HiveSpendJournal.Plan(tx, hive, HiveSpendJournal.Action.BULB_BIRTH, count * 25L, pos.asLong(), instance);
        try {
            var result = data.prepareSpendDurably(plan);
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_birth_prepare pos={} hive={} instance={} tx={} count={} amount={} result={}",
                    pos, hive, instance, tx, count, plan.cost(), result);
            if (result != HiveSpendJournal.Result.APPLIED) return Outcome.BLOCKED;
        } catch (IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_birth_prepare_error pos={} hive={} tx={} reason={} action_started=false", pos, hive, tx, failure.toString());
            return Outcome.BLOCKED;
        }
        // From here, onRemove may damage entities or run arbitrary callbacks. No automatic refund,
        // even when removeBlock returns false or no child is inserted.
        try {
            if (!level.removeBlock(pos, false) || level.getBlockState(pos).is(ModBlocks.FLESH_BULB.get())
                    || level.getBlockEntity(pos) == bulb) return uncertain(pos, tx, "remove");
            var remaining = data.block(pos.asLong());
            if (remaining != null && (remaining.kind() != HiveOwnership.BlockKind.ORGAN
                    || !hive.equals(remaining.hive()) || !instance.equals(remaining.instance())
                    || !data.removeBlock(pos.asLong(), instance))) return uncertain(pos, tx, "source_registry");
            for (int i = 0; i < count; i++) {
                LivingEntity child = candidates.get(i);
                if (!childId(tx, i).equals(child.getUUID()) || !HiveFocusGame.bindProduced(level, hive, child))
                    return uncertain(pos, tx, "bind");
                if (!level.addFreshEntity(child)) {
                    if (!HiveFocusGame.forgetUnspawned(level, hive, child)) return uncertain(pos, tx, "unbind");
                    return uncertain(pos, tx, "insertion_rejected");
                }
                if (!hive.equals(HiveFocusGame.memberHive(level, child))) return uncertain(pos, tx, "member_mismatch");
            }
            var result = data.settleSpend(tx, HiveSpendJournal.Evidence.SUCCEEDED);
            if (result != HiveSpendJournal.Result.APPLIED) throw new IllegalStateException("cannot settle bulb hatch " + tx);
            data.flushDurably();
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_birth_settle pos={} hive={} instance={} tx={} count={} world_save_atomic=false", pos, hive, instance, tx, count);
            return Outcome.HATCHED;
        } catch (RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_birth_exception pos={} hive={} instance={} tx={} reason={} recovery_required=true", pos, hive, instance, tx, failure.toString());
            throw failure;
        }
    }
    private static Outcome uncertain(BlockPos pos, UUID tx, String reason) {
        CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_birth_uncertain pos={} tx={} reason={} held=true", pos, tx, reason);
        return Outcome.UNCERTAIN;
    }
}
