package com.carnis.mod.entity.ai;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.entity.HiveSentinelEntity;
import com.carnis.mod.entity.HivemindLinkedMob;
import com.carnis.mod.event.NeuroArmorEventHandler;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.entity.animal.horse.AbstractHorse;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.util.Mth;
import net.minecraft.core.registries.Registries;
import java.util.EnumSet;
import java.util.UUID;

/** A temporary, interruptible investigation of the guard, not hypnosis or an attack order. */
public final class SentinelProvocation {
    private static final double RADIUS = 128D;
    private static final TagKey<EntityType<?>> IMMUNE = TagKey.create(Registries.ENTITY_TYPE,
            new ResourceLocation(CarnisMod.MOD_ID, "sentinel_signal_immune"));
    private SentinelProvocation() { }

    public static boolean eligible(Mob mob) {
        return mob.isAlive() && !mob.isRemoved() && !mob.isNoAi() && !mob.isPassenger() && !mob.isVehicle()
                && !mob.isLeashed() && !(mob instanceof HivemindLinkedMob) && !NeuralMossBlock.isHive(mob)
                && !NeuroArmorEventHandler.isHiveEntity(mob) && !mob.getType().is(IMMUNE)
                && !(mob instanceof TamableAnimal tame && tame.isTame())
                && !(mob instanceof AbstractHorse horse && horse.isTamed())
                && !(mob instanceof OwnableEntity owner && owner.getOwnerUUID() != null);
    }

    /** Only loaded entities are visited. The signal itself never spawns or loads anything. */
    public static void pulse(ServerLevel level, HiveSentinelEntity guard) {
        if (!guard.isAlive() || guard.signalDigestionTarget(level) == null) return;
        Vec3 center = guard.position();
        level.playSound(null, guard.blockPosition(), com.carnis.mod.init.ModSounds.PHANTOM_WHISPER.get(),
                net.minecraft.sounds.SoundSource.HOSTILE, 2.0F, 0.8F);
        level.sendParticles(net.minecraft.core.particles.ParticleTypes.ELECTRIC_SPARK,
                guard.getX(), guard.getY(0.5D), guard.getZ(), 18, .5D, .5D, .5D, .02D);
        for (Mob mob : level.getEntitiesOfClass(Mob.class, AABB.ofSize(center, RADIUS * 2, RADIUS * 2, RADIUS * 2),
                m -> eligible(m) && m.position().distanceToSqr(center) <= RADIUS * RADIUS)) {
            Investigation existing = null;
            for (var wrapped : mob.goalSelector.getAvailableGoals()) {
                if (wrapped.getGoal() instanceof Investigation goal) { existing = goal; break; }
            }
            if (existing != null) existing.refresh(level, guard);
            else {
                Investigation goal = new Investigation(mob, level, guard);
                // Below ordinary combat/panic in vanilla; no target is assigned or cleared.
                mob.goalSelector.addGoal(3, goal);
            }
        }
    }

    private static final class Investigation extends Goal {
        private final Mob mob;
        private UUID guardId;
        private long until;
        private int repath;
        Investigation(Mob mob, ServerLevel level, HiveSentinelEntity guard) {
            this.mob = mob; this.guardId = guard.getUUID(); this.until = level.getGameTime() + 1200L;
            this.repath = mob.getRandom().nextInt(20); setFlags(EnumSet.of(Flag.MOVE));
        }
        void refresh(ServerLevel level, HiveSentinelEntity guard) {
            // A different nearby hive does not steal an in-progress investigation.
            if (until > level.getGameTime() && !guard.getUUID().equals(guardId)
                    && level.getEntity(guardId) instanceof HiveSentinelEntity current && current.isAlive()) return;
            guardId = guard.getUUID(); until = level.getGameTime() + 1200L;
        }
        private HiveSentinelEntity guard(ServerLevel level) {
            return level.getEntity(guardId) instanceof HiveSentinelEntity g && g.isAlive() ? g : null;
        }
        @Override public boolean canUse() {
            if (!(mob.level() instanceof ServerLevel level) || !eligible(mob) || level.getGameTime() >= until
                    || mob.getTarget() != null || mob.isOnFire()) return false;
            HiveSentinelEntity guard = guard(level);
            return guard != null && mob.distanceToSqr(guard) > 12D * 12D;
        }
        @Override public boolean canContinueToUse() { return canUse(); }
        @Override public void stop() { mob.getNavigation().stop(); }
        @Override public void tick() {
            if (!(mob.level() instanceof ServerLevel level) || --repath > 0) return;
            repath = 20 + mob.getRandom().nextInt(20);
            HiveSentinelEntity guard = guard(level);
            if (guard == null) return;
            Vec3 destination = guard.position();
            if (mob.distanceToSqr(destination) > 24D * 24D
                    || mob.getNavigation() instanceof net.minecraft.world.entity.ai.navigation.WaterBoundPathNavigation)
                destination = waypoint(level, destination);
            if (destination != null) mob.getNavigation().moveTo(destination.x, destination.y, destination.z, 1.0D);
        }
        /** Short loaded ground waypoints permit long journeys without teleportation or chunk loading. */
        private Vec3 waypoint(ServerLevel level, Vec3 target) {
            double dx = target.x - mob.getX(), dz = target.z - mob.getZ();
            double len = Math.sqrt(dx * dx + dz * dz);
            if (len < 1D) return null;
            for (int i = 0; i < 12; i++) {
                double forward = 5D + mob.getRandom().nextDouble() * 7D;
                double side = (mob.getRandom().nextDouble() - .5D) * 8D;
                int x = Mth.floor(mob.getX() + dx / len * forward - dz / len * side);
                int z = Mth.floor(mob.getZ() + dz / len * forward + dx / len * side);
                for (int dy : new int[]{0, 1, -1, 2, -2, 3, -3}) {
                    BlockPos p = new BlockPos(x, mob.blockPosition().getY() + dy, z);
                    if (level.isOutsideBuildHeight(p.below()) || level.isOutsideBuildHeight(p.above())
                            || !level.hasChunkAt(p) || !level.hasChunkAt(p.below()) || !level.hasChunkAt(p.above())) continue;
                    if (mob.getNavigation() instanceof net.minecraft.world.entity.ai.navigation.WaterBoundPathNavigation) {
                        if (level.getFluidState(p).is(net.minecraft.tags.FluidTags.WATER))
                            return new Vec3(x + .5D, p.getY() + .5D, z + .5D);
                    } else if (mob.getNavigation() instanceof net.minecraft.world.entity.ai.navigation.FlyingPathNavigation) {
                        if (level.getBlockState(p).getCollisionShape(level, p).isEmpty()
                                && level.getBlockState(p.above()).getCollisionShape(level, p.above()).isEmpty())
                            return new Vec3(x + .5D, p.getY() + .5D, z + .5D);
                    } else if (level.getBlockState(p).getCollisionShape(level, p).isEmpty()
                            && level.getBlockState(p.above()).getCollisionShape(level, p.above()).isEmpty()
                            && level.getBlockState(p.below()).isFaceSturdy(level, p.below(), net.minecraft.core.Direction.UP))
                        return new Vec3(x + .5D, p.getY(), z + .5D);
                }
            }
            return null;
        }
    }
}
