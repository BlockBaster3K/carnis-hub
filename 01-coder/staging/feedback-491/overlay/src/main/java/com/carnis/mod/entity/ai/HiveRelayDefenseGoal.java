package com.carnis.mod.entity.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.Goal;
import java.util.EnumSet;

/** A relay order survives chunk unloads and finishes at the attacker's last known location. */
public final class HiveRelayDefenseGoal extends Goal {
    private static final String POS = "carnis:relay_defense_pos";
    private static final String DIM = "carnis:relay_defense_dim";
    private static final String ATTACKER = "carnis:relay_defense_attacker";
    private final Mob mob;
    private int repath;
    public HiveRelayDefenseGoal(Mob mob) { this.mob = mob; setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK)); }
    public static boolean ordered(Mob mob) { return mob.getPersistentData().contains(POS); }
    /** Used only for tracking a sound episode while defenders travel without a combat target. */
    public static java.util.UUID orderedAttacker(Mob mob) {
        CompoundTag tag = mob.getPersistentData();
        return ordered(mob) && tag.hasUUID(ATTACKER)
                && mob.level().dimension().location().toString().equals(tag.getString(DIM))
                ? tag.getUUID(ATTACKER) : null;
    }
    public static void order(Mob mob, ServerLevel level, BlockPos pos, LivingEntity attacker) {
        CompoundTag tag = mob.getPersistentData();
        tag.putLong(POS, pos.asLong()); tag.putString(DIM, level.dimension().location().toString());
        tag.putUUID(ATTACKER, attacker.getUUID());
        mob.setTarget(null);
        tag.remove(CarnisFeedingGoal.DEADLINE); tag.remove("carnis:feeding_travel");
        if (mob instanceof com.carnis.mod.entity.AssimilatingMob a) a.setAssimilating(false);
    }
    private BlockPos destination(ServerLevel level) {
        CompoundTag tag = mob.getPersistentData();
        if (!tag.contains(POS) || !level.dimension().location().toString().equals(tag.getString(DIM))) return null;
        return BlockPos.of(tag.getLong(POS));
    }
    @Override public boolean canUse() {
        return mob.isAlive() && mob.level() instanceof ServerLevel level && destination(level) != null;
    }
    @Override public boolean canContinueToUse() { return canUse(); }
    @Override public void start() { repath = 0; }
    @Override public void stop() { mob.getNavigation().stop(); }
    @Override public void tick() {
        if (!(mob.level() instanceof ServerLevel level)) return;
        BlockPos pos = destination(level);
        if (pos == null) return;
        if (mob.distanceToSqr(pos.getX() + .5D, pos.getY() + .5D, pos.getZ() + .5D) <= 36D) {
            CompoundTag tag = mob.getPersistentData();
            LivingEntity attacker = tag.hasUUID(ATTACKER) && level.getEntity(tag.getUUID(ATTACKER)) instanceof LivingEntity living
                    ? living : null;
            tag.remove(POS); tag.remove(DIM); tag.remove(ATTACKER);
            if (attacker != null && mob.distanceToSqr(attacker) <= 32D * 32D && mob.hasLineOfSight(attacker))
                HiveSwarmCoordinator.alertTarget(mob, attacker);
            return;
        }
        // Target selectors may have acquired someone while travelling; the fixed rally point wins.
        if (mob.getTarget() != null) mob.setTarget(null);
        if (--repath <= 0) {
            repath = 20;
            if (level.hasChunkAt(pos)) mob.getNavigation().moveTo(pos.getX() + .5D, pos.getY(), pos.getZ() + .5D, 1.15D);
            else mob.getNavigation().stop();
        }
    }
}
