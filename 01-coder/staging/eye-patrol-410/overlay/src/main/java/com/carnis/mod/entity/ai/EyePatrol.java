package com.carnis.mod.entity.ai;

import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.block.entity.AllSeeingEyeBlockEntity;
import com.carnis.mod.block.entity.HiveEyeBlockEntity;
import com.carnis.mod.entity.CarnisSkystalkerEntity;
import com.carnis.mod.entity.CerebralNexusEntity;
import com.carnis.mod.entity.HiveSentinelEntity;
import com.carnis.mod.world.EyeRelayNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.RandomStrollGoal;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import java.util.ArrayList;
import java.util.EnumSet;

/** An eye assigns only loaded hive mobs. A persistent home survives an alarm and chunk unload. */
public final class EyePatrol {
    private static final String HOME = "carnis:patrol_eye";
    private static final String DIM = "carnis:patrol_dim";
    private static final String GREAT = "carnis:patrol_great";
    private EyePatrol() { }

    public static boolean eligible(Mob mob) {
        return mob.isAlive() && !mob.isNoAi() && NeuralMossBlock.isHive(mob)
                && !(mob instanceof CerebralNexusEntity) && !(mob instanceof HiveSentinelEntity);
    }

    /** A loaded, existing eye has precedence over a different eye, even while temporarily disabled. */
    private static boolean validHome(ServerLevel level, Mob mob) {
        CompoundTag tag = mob.getPersistentData();
        if (!tag.contains(HOME) || !tag.getString(DIM).equals(level.dimension().location().toString())) return false;
        BlockPos pos = BlockPos.of(tag.getLong(HOME));
        if (!level.hasChunkAt(pos)) return true; // Do not load chunks or steal a sleeping assignment.
        return tag.getBoolean(GREAT) ? level.getBlockEntity(pos) instanceof AllSeeingEyeBlockEntity
                : level.getBlockEntity(pos) instanceof HiveEyeBlockEntity;
    }

    /** Radius zero means disabled or unloaded; no active ability survives disabled relays. */
    private static int radius(ServerLevel level, Mob mob) {
        if (!validHome(level, mob)) return 0;
        CompoundTag tag = mob.getPersistentData();
        BlockPos pos = BlockPos.of(tag.getLong(HOME));
        if (!level.hasChunkAt(pos)) return 0;
        boolean great = tag.getBoolean(GREAT);
        int relays = EyeRelayNetwork.get(level).activeEye(level, pos, great);
        return relays == 0 ? 0 : great ? (relays >= 2 ? 48 : 24) : 18;
    }

    public static boolean hasActiveHome(Mob mob) {
        return mob.level() instanceof ServerLevel level && radius(level, mob) > 0;
    }

    public static void scan(ServerLevel level, BlockPos eye, boolean great, int radius) {
        if (Math.floorMod(level.getGameTime() + eye.asLong(), 40L) != 0) return;
        Vec3 center = Vec3.atCenterOf(eye);
        for (Mob mob : level.getEntitiesOfClass(Mob.class, AABB.ofSize(center, radius * 2D, radius * 2D, radius * 2D),
                m -> eligible(m) && m.position().distanceToSqr(center) <= radius * radius)) {
            // A formerly NoAI mob can become available after joining the world.
            install(mob);
            if (validHome(level, mob)) continue;
            CompoundTag tag = mob.getPersistentData();
            tag.putLong(HOME, eye.asLong());
            tag.putString(DIM, level.dimension().location().toString());
            tag.putBoolean(GREAT, great);
            // SBL's only idle walk for the amalgam is random wandering. Discard that
            // stale idle command, but never touch combat or another running task.
            if (mob instanceof com.carnis.mod.entity.FleshAmalgamEntity
                    && com.carnis.mod.compat.sbl.SmartBrainIntegration.isActive(mob)
                    && mob.getTarget() == null && !mob.getBrain().hasMemoryValue(MemoryModuleType.ATTACK_TARGET)
                    && !HiveRelayDefenseGoal.ordered(mob) && HiveSwarmCoordinator.defensePosition(mob) == null
                    && mob.goalSelector.getRunningGoals().noneMatch(w -> w.getGoal().getFlags().contains(Goal.Flag.MOVE))) {
                mob.getBrain().eraseMemory(MemoryModuleType.WALK_TARGET);
            }
        }
    }

    /** Replace only ordinary autonomous wandering; every other goal retains its original priority. */
    public static void install(Mob mob) {
        if (!eligible(mob)) return;
        var selector = mob.goalSelector;
        if (selector.getAvailableGoals().stream().anyMatch(w -> w.getGoal() instanceof PatrolGoal)) return;
        for (var wrapped : new ArrayList<>(selector.getAvailableGoals())) {
            Goal goal = wrapped.getGoal();
            if (goal instanceof RandomStrollGoal || mob instanceof CarnisSkystalkerEntity
                    && goal.getClass().getSimpleName().equals("CirclingGoal")) {
                int priority = wrapped.getPriority();
                selector.removeGoal(goal);
                selector.addGoal(priority, new GuardedWander(mob, goal));
            }
        }
        // Lowest priority: work, nesting, feeding, escort, alarm and combat can all interrupt it.
        selector.addGoal(Integer.MAX_VALUE - 1, new PatrolGoal(mob));
    }

    private static final class GuardedWander extends Goal {
        private final Mob mob;
        private final Goal original;
        GuardedWander(Mob mob, Goal original) {
            this.mob = mob; this.original = original; setFlags(original.getFlags().clone());
        }
        @Override public boolean canUse() { return !hasActiveHome(mob) && original.canUse(); }
        @Override public boolean canContinueToUse() { return !hasActiveHome(mob) && original.canContinueToUse(); }
        @Override public boolean isInterruptable() { return original.isInterruptable(); }
        @Override public boolean requiresUpdateEveryTick() { return original.requiresUpdateEveryTick(); }
        @Override public void start() { original.start(); }
        @Override public void stop() { original.stop(); }
        @Override public void tick() { original.tick(); }
    }

    private static final class PatrolGoal extends Goal {
        private final Mob mob;
        private int retry;
        PatrolGoal(Mob mob) { this.mob = mob; setFlags(EnumSet.of(Flag.MOVE)); }
        private boolean free() {
            return eligible(mob) && !mob.isPassenger() && !mob.isVehicle() && !mob.isLeashed()
                    && mob.getTarget() == null && !mob.getBrain().hasMemoryValue(MemoryModuleType.ATTACK_TARGET)
                    && !mob.getBrain().hasMemoryValue(MemoryModuleType.WALK_TARGET)
                    && !HiveRelayDefenseGoal.ordered(mob) && HiveSwarmCoordinator.defensePosition(mob) == null
                    && !mob.getPersistentData().contains(CarnisFeedingGoal.DEADLINE) && hasActiveHome(mob);
        }
        @Override public boolean canUse() { return free(); }
        @Override public boolean canContinueToUse() { return free(); }
        @Override public void start() { mob.getNavigation().stop(); retry = mob.getRandom().nextInt(20); }
        @Override public void stop() { mob.getNavigation().stop(); }
        @Override public boolean requiresUpdateEveryTick() { return true; }
        @Override public void tick() {
            ServerLevel level = (ServerLevel) mob.level();
            int radius = radius(level, mob);
            if (radius == 0) return;
            Vec3 center = Vec3.atCenterOf(BlockPos.of(mob.getPersistentData().getLong(HOME)));
            double currentDistance = mob.position().distanceToSqr(center);
            boolean outside = currentDistance > (radius - 2D) * (radius - 2D);
            // A destroyed relay can shrink the territory during an existing patrol path.
            Path activePath = mob.getNavigation().getPath();
            if (activePath != null && !mob.getNavigation().isDone()) {
                for (int i = activePath.getNextNodeIndex(); i < activePath.getNodeCount(); i++) {
                    double d = Vec3.atCenterOf(activePath.getNodePos(i)).distanceToSqr(center);
                    if ((!outside && d > (radius - 1D) * (radius - 1D))
                            || (outside && d > currentDistance + 4D)) {
                        mob.getNavigation().stop(); retry = 0; break;
                    }
                }
            }
            if (--retry > 0 || !mob.getNavigation().isDone()) return;
            retry = 40 + mob.getRandom().nextInt(40);
            for (int attempt = 0; attempt < 4; attempt++) {
                double dx = mob.getRandom().nextInt(25) - 12;
                double dz = mob.getRandom().nextInt(25) - 12;
                if (outside) {
                    Vec3 toward = center.subtract(mob.position()).multiply(1, 0, 1);
                    if (toward.lengthSqr() > 0.01D) {
                        toward = toward.normalize().scale(10D);
                        dx = toward.x + (mob.getRandom().nextInt(7) - 3);
                        dz = toward.z + (mob.getRandom().nextInt(7) - 3);
                    }
                }
                BlockPos horizontal = BlockPos.containing(mob.getX() + dx, mob.getY(), mob.getZ() + dz);
                if (!level.hasChunkAt(horizontal)) continue;
                BlockPos destination = null;
                if (mob instanceof CarnisSkystalkerEntity) {
                    BlockPos p = horizontal.offset(0, mob.getRandom().nextInt(7) - 3, 0);
                    if (!level.isOutsideBuildHeight(p) && level.isEmptyBlock(p)) destination = p;
                } else {
                    for (int dy = 6; dy >= -6; dy--) {
                        BlockPos p = horizontal.offset(0, dy, 0);
                        if (!level.isOutsideBuildHeight(p.below()) && !level.isOutsideBuildHeight(p.above())
                                && level.getBlockState(p.below()).isSolidRender(level, p.below())
                                && level.isEmptyBlock(p) && level.isEmptyBlock(p.above())) { destination = p; break; }
                    }
                }
                if (destination == null) continue;
                double targetDistance = Vec3.atCenterOf(destination).distanceToSqr(center);
                if (outside ? targetDistance >= currentDistance : targetDistance > (radius - 2D) * (radius - 2D)) continue;
                Path path = mob.getNavigation().createPath(destination, 0);
                if (path == null || !path.canReach()) continue;
                boolean safe = true;
                for (int i = 0; i < path.getNodeCount(); i++) {
                    BlockPos node = path.getNodePos(i);
                    double distance = Vec3.atCenterOf(node).distanceToSqr(center);
                    if (!level.hasChunkAt(node) || (!outside && distance > (radius - 1D) * (radius - 1D))
                            || (outside && distance > currentDistance + 4D)) { safe = false; break; }
                }
                if (safe && mob.getNavigation().moveTo(path, 0.8D)) return;
            }
        }
    }
}
