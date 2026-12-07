package com.carnis.mod.entity.ai;

import com.carnis.mod.entity.AssimilatingMob;
import com.carnis.mod.init.ModSounds;
import com.carnis.mod.init.ModParticles;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

public final class CarnisFeedingGoal extends Goal {
    public static final String DEADLINE = "carnis:feeding_until";
    public static final String X = "carnis:feeding_x";
    public static final String Y = "carnis:feeding_y";
    public static final String Z = "carnis:feeding_z";
    /** Number of confirmed receipts consumed by this member. */
    public static final String ASSIMILATED = "carnis:assimilated";
    public static final String PREY = "carnis:feeding_prey";
    private static final String TRAVEL = "carnis:feeding_travel";
    private final Mob mob;
    private boolean facingLocked;
    private float feedingYaw;
    private float feedingPitch;
    private long nextSearch;

    public CarnisFeedingGoal(Mob mob) {
        this.mob = mob;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        if (!mob.isAlive() || !(mob.level() instanceof ServerLevel level)) return false;
        var tag = mob.getPersistentData();
        if (mob.getTarget() != null && mob.getTarget().isAlive()) return false;
        if (!tag.contains(DEADLINE)) {
            if (level.getGameTime() < nextSearch) return false;
            nextSearch = level.getGameTime() + 100L;
            BlockPos found = findNearby(level, mob.blockPosition(), 8, null);
            if (found == null) return false;
            var remains = (com.carnis.mod.block.entity.BiomassRemainsBlockEntity) level.getBlockEntity(found);
            tag.putUUID(PREY, remains.prey());
            tag.putDouble(X, found.getX() + .5D); tag.putDouble(Y, found.getY() + .5D); tag.putDouble(Z, found.getZ() + .5D);
            tag.putInt(DEADLINE, 0); tag.putInt(TRAVEL, 0);
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=feeding_found member={} prey={} pos={}", mob.getUUID(), remains.prey(), found);
        }
        if (!tag.hasUUID(PREY) || !tag.contains(X) || !tag.contains(Y) || !tag.contains(Z)
                || !Double.isFinite(tag.getDouble(X)) || !Double.isFinite(tag.getDouble(Y))
                || !Double.isFinite(tag.getDouble(Z))) {
            cancel("invalid_or_legacy_target");
            return false;
        }
        BlockPos pos = BlockPos.containing(tag.getDouble(X), tag.getDouble(Y), tag.getDouble(Z));
        if (level.isOutsideBuildHeight(pos) || !level.hasChunkAt(pos)) {
            cancel("target_unloaded_or_outside_world");
            return false;
        }
        return true;
    }

    private void cancel(String reason) {
        var tag = mob.getPersistentData();
        com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=feeding_cancelled member={} prey={} reason={}",
                mob.getUUID(), tag.hasUUID(PREY) ? tag.getUUID(PREY) : null, reason);
        tag.remove(DEADLINE); tag.remove(TRAVEL); tag.remove(PREY);
    }

    @Override
    public boolean canContinueToUse() {
        return canUse();
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void start() {
        facingLocked = false;
        setAssimilating(false);
        mob.setTarget(null);
    }

    @Override
    public void stop() {
        facingLocked = false;
        setAssimilating(false);
        mob.getNavigation().stop();
        if (mob.getPersistentData().contains(DEADLINE)) mob.getPersistentData().putInt(DEADLINE, 0);
    }

    @Override
    public void tick() {
        if (!canUse() || !(mob.level() instanceof ServerLevel level)) {
            stop();
            return;
        }
        var tag = mob.getPersistentData();
        Vec3 corpse = new Vec3(tag.getDouble(X), tag.getDouble(Y), tag.getDouble(Z));
        BlockPos remainsPos = findNearby(level, BlockPos.containing(corpse), 2, tag.getUUID(PREY));
        if (remainsPos == null) {
            int travel = tag.getInt(TRAVEL) + 1;
            tag.putInt(TRAVEL, travel); tag.putInt(DEADLINE, 0);
            setAssimilating(false); facingLocked = false; mob.getNavigation().stop();
            if (travel > 40) cancel("matching_eligible_remains_not_found");
            return;
        }
        corpse = Vec3.atCenterOf(remainsPos);
        tag.putDouble(X, corpse.x); tag.putDouble(Y, corpse.y); tag.putDouble(Z, corpse.z);
        mob.setTarget(null);
        if (mob.distanceToSqr(corpse) > 4.0D) {
            facingLocked = false; setAssimilating(false);
            int travel = tag.getInt(TRAVEL) + 1;
            tag.putInt(TRAVEL, travel); tag.putInt(DEADLINE, 0);
            if (travel > 200) cancel("travel_timeout");
            else if (travel % 10 == 1) mob.getNavigation().moveTo(corpse.x, corpse.y, corpse.z, 1.0D);
            return;
        }

        mob.getNavigation().stop();
        if (!facingLocked) {
            double dx = corpse.x - mob.getX(), dz = corpse.z - mob.getZ();
            double horizontal = Math.sqrt(dx * dx + dz * dz);
            float desiredYaw = horizontal < 1.0E-4D ? mob.getYRot()
                    : (float) Math.toDegrees(Math.atan2(-dx, dz));
            feedingYaw = mob.getYRot() + net.minecraft.util.Mth.wrapDegrees(desiredYaw - mob.getYRot());
            double dy = corpse.y - mob.getEyeY();
            feedingPitch = (float) net.minecraft.util.Mth.clamp(
                    -Math.toDegrees(Math.atan2(dy, Math.max(horizontal, 0.12D))), -70D, 70D);
            facingLocked = true;
        }
        mob.setYRot(feedingYaw);
        mob.setYHeadRot(feedingYaw);
        mob.setYBodyRot(feedingYaw);
        mob.setXRot(feedingPitch);
        setAssimilating(true);

        if (mob.tickCount % 20 == 0) {
            level.playSound(null, mob.blockPosition(), ModSounds.DIGESTOR_CHURN.get(),
                    SoundSource.HOSTILE, 1.0F, 1.0F);
        }
        if (mob.tickCount % 5 == 0) {
            Vec3 destination = mob.position().add(0.0D, mob.getBbHeight() * 0.55D, 0.0D);
            for (int i = 0; i < 2; i++) {
                Vec3 origin = corpse.add((level.random.nextDouble() - 0.5D) * 0.3D,
                        0.15D, (level.random.nextDouble() - 0.5D) * 0.3D);
                Vec3 velocity = destination.subtract(origin).scale(0.12D);
                level.sendParticles(ModParticles.BIOMASS_SPARK.get(), origin.x, origin.y, origin.z, 0,
                        velocity.x, velocity.y, velocity.z, 1.0D);
            }
        }
        if (tag.getInt(DEADLINE) + 1 >= 100) {
            tag.remove(DEADLINE);
            tag.remove(TRAVEL);
            boolean consumed = com.carnis.mod.world.HiveRemainsSettlement.consume(level, mob, remainsPos);
            tag.remove(PREY);
            setAssimilating(false);
            facingLocked = false;
            // Progress only follows a provenanced, successfully consumed receipt.
            if (consumed) {
                int assimilated = tag.getInt(ASSIMILATED) + 1;
                tag.putInt(ASSIMILATED, assimilated);
                com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=gestation_progress member={} pos={} assimilated={} required={} world_save_atomic=false",
                        mob.getUUID(), mob.blockPosition(), assimilated, CarnisGestationGoal.ASSIMILATIONS_FOR_HEART);
            } else {
                com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=feeding_unconfirmed member={} pos={} corpse={} reason=no_eligible_or_consumption_failed",
                        mob.getUUID(), mob.blockPosition(), corpse);
            }
        } else {
            tag.putInt(DEADLINE, tag.getInt(DEADLINE) + 1);
        }
    }

    /** Scan only already-loaded block entities. A kill order must match its exact prey UUID. */
    private BlockPos findNearby(ServerLevel level, BlockPos origin, int radius, java.util.UUID prey) {
        BlockPos best = null;
        double bestDistance = Double.MAX_VALUE;
        for (int cx = (origin.getX() - radius) >> 4; cx <= (origin.getX() + radius) >> 4; cx++)
            for (int cz = (origin.getZ() - radius) >> 4; cz <= (origin.getZ() + radius) >> 4; cz++) {
                var chunk = level.getChunkSource().getChunkNow(cx, cz);
                if (chunk == null) continue;
                for (var blockEntity : chunk.getBlockEntities().values()) {
                    if (!(blockEntity instanceof com.carnis.mod.block.entity.BiomassRemainsBlockEntity remains)) continue;
                    BlockPos pos = remains.getBlockPos();
                    int dx = pos.getX() - origin.getX(), dy = pos.getY() - origin.getY(), dz = pos.getZ() - origin.getZ();
                    if (Math.abs(dx) > radius || Math.abs(dz) > radius || Math.abs(dy) > 4
                            || prey != null && !prey.equals(remains.prey())) continue;
                    double distance = mob.distanceToSqr(pos.getX() + .5D, pos.getY() + .5D, pos.getZ() + .5D);
                    if (distance < bestDistance && com.carnis.mod.world.HiveRemainsSettlement.mayConsume(level, mob, pos)) {
                        best = pos.immutable(); bestDistance = distance;
                    }
                }
            }
        return best;
    }

    private void setAssimilating(boolean value) {
        if (mob instanceof AssimilatingMob assimilatingMob) {
            assimilatingMob.setAssimilating(value);
        }
    }
}
