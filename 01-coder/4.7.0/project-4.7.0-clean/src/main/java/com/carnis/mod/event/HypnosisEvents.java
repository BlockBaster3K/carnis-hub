package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.HiveSentinelEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import java.util.EnumSet;

@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class HypnosisEvents {
    private static final String UNTIL = "carnis:trance_until", POOL = "carnis:trance_pool";
    private static final String SENTINEL = "carnis:trance_sentinel", PROGRESS = "carnis:trance_progress";
    private static final String BEST = "carnis:trance_best", RETRY = "carnis:trance_retry";
    private static final long STALL_LIMIT = 600, RETRY_DELAY = 200;
    private HypnosisEvents() { }

    /** Eye orders must not overwrite a live sentinel order. */
    public static void apply(Mob mob, ServerLevel level, BlockPos pool) {
        if (mob.getPersistentData().hasUUID(SENTINEL)) return;
        mob.getPersistentData().putLong(UNTIL, level.getGameTime() + 60);
        if (pool == null) mob.getPersistentData().remove(POOL); else mob.getPersistentData().putLong(POOL, pool.asLong());
    }

    public static void applySentinel(Mob mob, ServerLevel level, HiveSentinelEntity guard, BlockPos target) {
        var data = mob.getPersistentData();
        if (data.hasUUID(SENTINEL) || data.getLong(RETRY) > level.getGameTime()) return;
        data.putUUID(SENTINEL, guard.getUUID());
        data.putLong(POOL, target.asLong());
        data.putLong(UNTIL, Long.MAX_VALUE);
        data.putLong(PROGRESS, level.getGameTime());
        data.putDouble(BEST, mob.distanceToSqr(target.getX() + .5D, target.getY(), target.getZ() + .5D));
    }

    private static void clearOrder(Mob mob, ServerLevel level, boolean stalled) {
        var data = mob.getPersistentData();
        data.remove(SENTINEL); data.remove(UNTIL); data.remove(POOL); data.remove(PROGRESS); data.remove(BEST);
        if (stalled) data.putLong(RETRY, level.getGameTime() + RETRY_DELAY);
    }

    @SubscribeEvent public static void tick(LivingEvent.LivingTickEvent event) {
        if (!(event.getEntity() instanceof Mob mob) || !(mob.level() instanceof ServerLevel level)) return;
        if (mob.tickCount % 10 != 0) return;
        var data = mob.getPersistentData();
        if (data.hasUUID(SENTINEL)) {
            if (!(level.getEntity(data.getUUID(SENTINEL)) instanceof HiveSentinelEntity guard) || !guard.isAlive()
                    || !com.carnis.mod.world.HiveCommand.isPeacefulPrey(mob)) {
                clearOrder(mob, level, false);
            } else {
                BlockPos target = guard.digestionTarget(level);
                if (target == null || !isHypnotizableTarget(level, target)) {
                    clearOrder(mob, level, false);
                } else {
                    double distance = mob.distanceToSqr(target.getX() + .5D, target.getY(), target.getZ() + .5D);
                    if (!data.contains(POOL) || data.getLong(POOL) != target.asLong()) {
                        data.putLong(POOL, target.asLong()); data.putDouble(BEST, distance);
                        data.putLong(PROGRESS, level.getGameTime());
                    } else if (distance + 1.0D < data.getDouble(BEST)) {
                        data.putDouble(BEST, distance); data.putLong(PROGRESS, level.getGameTime());
                    }
                    boolean organ = level.getBlockState(target).is(ModBlocks.STOMACH_POOL.get())
                            || level.getBlockState(target).is(ModBlocks.ABYSSAL_MAW.get());
                    boolean inAcid = level.getFluidState(mob.blockPosition()).is(com.carnis.mod.init.ModFluids.GASTRIC_ACID_SOURCE.get())
                            || level.getFluidState(mob.blockPosition()).is(com.carnis.mod.init.ModFluids.GASTRIC_ACID_FLOWING.get());
                    if (organ && distance <= 2.25D) clearOrder(mob, level, false);
                    else if (!(inAcid && distance <= 6.25D) && level.getGameTime() - data.getLong(PROGRESS) > STALL_LIMIT)
                        clearOrder(mob, level, true);
                }
            }
        }
        boolean active = data.getLong(UNTIL) > level.getGameTime();
        TranceGoal found = null;
        for (var wrapped : mob.goalSelector.getAvailableGoals())
            if (wrapped.getGoal() instanceof TranceGoal g) { found = g; break; }
        if (active && found == null) mob.goalSelector.addGoal(1, new TranceGoal(mob));
        else if (!active && found != null) {
            mob.goalSelector.removeGoal(found);
            data.remove(UNTIL); data.remove(POOL);
        }
    }

    private static boolean isHypnotizableTarget(ServerLevel level, BlockPos pool) {
        if (!level.hasChunkAt(pool)) return false;
        var state = level.getBlockState(pool);
        if (state.is(ModBlocks.STOMACH_POOL.get()) || state.is(ModBlocks.ABYSSAL_MAW.get())) return true;
        return com.carnis.mod.world.HiveCommand.usableBasin(level, pool);
    }

    /** Try a short waypoint toward the target without probing unloaded terrain. */
    private static net.minecraft.world.phys.Vec3 loadedWaypoint(ServerLevel level, Mob mob, net.minecraft.world.phys.Vec3 target) {
        double dx = target.x - mob.getX(), dz = target.z - mob.getZ();
        double length = Math.sqrt(dx * dx + dz * dz);
        if (length < 1.0D) return null;
        for (int i = 0; i < 12; i++) {
            double forward = 5.0D + mob.getRandom().nextDouble() * 7.0D;
            double side = (mob.getRandom().nextDouble() - .5D) * 8.0D;
            int x = net.minecraft.util.Mth.floor(mob.getX() + dx / length * forward - dz / length * side);
            int z = net.minecraft.util.Mth.floor(mob.getZ() + dz / length * forward + dx / length * side);
            for (int dy : new int[]{0, 1, -1, 2, -2, 3, -3}) {
                BlockPos pos = new BlockPos(x, mob.blockPosition().getY() + dy, z);
                if (level.isOutsideBuildHeight(pos.below()) || level.isOutsideBuildHeight(pos.above())
                        || !level.hasChunkAt(pos) || !level.hasChunkAt(pos.below()) || !level.hasChunkAt(pos.above())) continue;
                if (level.getBlockState(pos).getCollisionShape(level, pos).isEmpty()
                        && level.getBlockState(pos.above()).getCollisionShape(level, pos.above()).isEmpty()
                        && level.getBlockState(pos.below()).isFaceSturdy(level, pos.below(), net.minecraft.core.Direction.UP))
                    return new net.minecraft.world.phys.Vec3(x + .5D, pos.getY(), z + .5D);
            }
        }
        return null;
    }

    private static final class TranceGoal extends Goal {
        private final Mob mob;
        TranceGoal(Mob mob) { this.mob = mob; setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK)); }
        @Override public boolean canUse() { return mob.level() instanceof ServerLevel l && mob.getPersistentData().getLong(UNTIL) > l.getGameTime(); }
        @Override public boolean canContinueToUse() { return canUse(); }
        @Override public void start() { mob.getNavigation().stop(); }
        @Override public void stop() { mob.getNavigation().stop(); }
        @Override public void tick() {
            if (!(mob.level() instanceof ServerLevel level)) return;
            if (!mob.getPersistentData().contains(POOL)) { mob.getNavigation().stop(); return; }
            BlockPos pool = BlockPos.of(mob.getPersistentData().getLong(POOL));
            if (!isHypnotizableTarget(level, pool)) { mob.getNavigation().stop(); return; }
            if (mob.getPersistentData().hasUUID(SENTINEL)
                    && mob.distanceToSqr(pool.getX() + .5D, pool.getY(), pool.getZ() + .5D) <= 6.25D
                    && (level.getFluidState(mob.blockPosition()).is(com.carnis.mod.init.ModFluids.GASTRIC_ACID_SOURCE.get())
                    || level.getFluidState(mob.blockPosition()).is(com.carnis.mod.init.ModFluids.GASTRIC_ACID_FLOWING.get()))) {
                mob.getNavigation().stop();
                mob.setDeltaMovement(0.0D, mob.getDeltaMovement().y, 0.0D);
                return;
            }
            if (mob.tickCount % 20 == 0) {
                var destination = new net.minecraft.world.phys.Vec3(pool.getX() + .5D, pool.getY(), pool.getZ() + .5D);
                if (mob.distanceToSqr(destination) > 24D * 24D) {
                    destination = loadedWaypoint(level, mob, destination);
                    if (destination == null) return;
                }
                mob.getNavigation().moveTo(destination.x, destination.y, destination.z, 0.9D);
            }
        }
        @Override public boolean requiresUpdateEveryTick() { return true; }
    }
}
