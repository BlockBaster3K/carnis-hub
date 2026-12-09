package com.carnis.mod.entity.ai;

import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.init.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.phys.Vec3;
import java.util.EnumSet;

public final class CarnisGestationGoal extends Goal {
    /**
     * 3.18.3: сердце рождается после {@value #ASSIMILATIONS_FOR_HEART} усвоенных
     * трупов. Раньше моб шёл к упитанному виду через случай 1/100 за тик и
     * порог 200 биомассы — сердце фактически не появлялось никогда (костёр
     * биомассы на распространение плоти съедал накопления быстрее, чем они
     * били 200), поэтому улей распространялся, но не эволюционировал.
     */
    public static final int ASSIMILATIONS_FOR_HEART = 2;
    private final Mob mob;
    private int ticks;
    private long nextBlockedLog;
    public CarnisGestationGoal(Mob mob) { this.mob = mob; setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK)); }
    @Override public boolean canUse() {
        if (!(mob.level() instanceof ServerLevel level)
                || mob.getPersistentData().getInt(CarnisFeedingGoal.ASSIMILATED) < ASSIMILATIONS_FOR_HEART) return false;
        String reason = blockedReason(level);
        if (!"ok".equals(reason)) {
            if (level.getGameTime() >= nextBlockedLog) {
                nextBlockedLog = level.getGameTime() + 200L;
                com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=gestation_blocked member={} pos={} assimilated={} reason={}",
                        mob.getUUID(), mob.blockPosition(), mob.getPersistentData().getInt(CarnisFeedingGoal.ASSIMILATED), reason);
            }
            return false;
        }
        return true;
    }
    private String blockedReason(ServerLevel level) {
        if (mob.getTarget() != null) return "has_target";
        if (!mob.onGround()) return "not_on_ground";
        if (mob.getPersistentData().contains(CarnisFeedingGoal.DEADLINE)) return "feeding";
        if (!level.getGameRules().getBoolean(GameRules.RULE_MOBGRIEFING)) return "mob_griefing_disabled";
        if (!safeGround(level)) return "unsafe_ground";
        return areaReason(level);
    }
    @Override public boolean canContinueToUse() {
        return ticks < 60 && mob.isAlive() && mob.level() instanceof ServerLevel level && mob.getTarget() == null
                && !mob.getPersistentData().contains(CarnisFeedingGoal.DEADLINE)
                && level.getGameRules().getBoolean(GameRules.RULE_MOBGRIEFING) && safeGround(level)
                && mob.getPersistentData().getInt(CarnisFeedingGoal.ASSIMILATED) >= ASSIMILATIONS_FOR_HEART
                && noHeartInLoadedArea(level);
    }
    @Override public boolean requiresUpdateEveryTick() { return true; }
    @Override public void start() {
        ticks = 0;
        mob.getNavigation().stop();
        setAssimilating(true);
        com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=gestation_started member={} pos={} assimilated={}", mob.getUUID(), mob.blockPosition(), mob.getPersistentData().getInt(CarnisFeedingGoal.ASSIMILATED));
    }
    @Override public void stop() {
        setAssimilating(false);
        mob.getNavigation().stop();
        if (ticks < 60 && mob.level() instanceof ServerLevel level)
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=gestation_interrupted member={} pos={} ticks={} reason={}", mob.getUUID(), mob.blockPosition(), ticks, blockedReason(level));
    }
    @Override public void tick() {
        if (!(mob.level() instanceof ServerLevel level)) return;
        mob.getNavigation().stop();
        if (++ticks == 1) level.playSound(null, mob.blockPosition(), ModSounds.AMALGAM_ROAR.get(), SoundSource.HOSTILE, 1.0F, 1.0F);
        if (ticks % 5 == 0) level.sendParticles(ParticleTypes.CRIMSON_SPORE, mob.getX(), mob.getY(), mob.getZ(), 12, .35, .2, .35, .03);
        if (ticks >= 60 && level.getGameRules().getBoolean(GameRules.RULE_MOBGRIEFING)
                && safeGround(level) && noHeartInLoadedArea(level)) {
            BlockPos ground = mob.blockPosition().below();
            BlockPos heartPos = mob.blockPosition();
            var identity = com.carnis.mod.economy.HiveNodeIdentity.readEntity(mob.getPersistentData(), mob.getUUID());
            if (!identity.isValid()) return;
            var old = level.getBlockState(heartPos);
            if (level.setBlockAndUpdate(heartPos, ModBlocks.PULSING_HEART.get().defaultBlockState())) {
                if (identity.isBound()) {
                    if (!(level.getBlockEntity(heartPos) instanceof PulsingHeartBlockEntity heart)
                            || !com.carnis.mod.economy.HiveFocusGame.mature(level, mob, heart)) {
                        boolean restored = level.getBlockState(heartPos).is(ModBlocks.PULSING_HEART.get())
                                && level.setBlockAndUpdate(heartPos, old);
                        com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_placement_failed parent={} pos={} rollback={}",
                                mob.getUUID(), heartPos, restored);
                        return;
                    }
                    // Only the newly matured infected member's proven heart can seed the birth star.
                    com.carnis.mod.world.infection.HeartBirthInfection.apply(level, heart);
                }
                mob.discard();
            }
        }
    }
    private void setAssimilating(boolean value) {
        if (mob instanceof com.carnis.mod.entity.AssimilatingMob assimilatingMob) {
            assimilatingMob.setAssimilating(value);
        }
    }
    private boolean safeGround(ServerLevel level) {
        BlockPos heartPos = mob.blockPosition(), support = heartPos.below();
        if (!level.hasChunkAt(support) || !level.hasChunkAt(heartPos)
                || level.isOutsideBuildHeight(support) || level.isOutsideBuildHeight(heartPos)
                || !com.carnis.mod.economy.DestructionFence.unclaimed(level, support)
                || !com.carnis.mod.economy.DestructionFence.allowed(level, heartPos)) return false;
        var floor = level.getBlockState(support);
        var target = level.getBlockState(heartPos);
        return !floor.isAir() && floor.getFluidState().isEmpty() && floor.isSolidRender(level, support)
                && target.isAir() && level.getBlockEntity(heartPos) == null;
    }
    private boolean noHeartInLoadedArea(ServerLevel level) { return "ok".equals(areaReason(level)); }
    private String areaReason(ServerLevel level) {
        BlockPos origin = mob.blockPosition();
        int minX = (origin.getX() - 48) >> 4, maxX = (origin.getX() + 48) >> 4;
        int minZ = (origin.getZ() - 48) >> 4, maxZ = (origin.getZ() + 48) >> 4;
        Vec3 center = mob.position();
        for (int x = minX; x <= maxX; x++) for (int z = minZ; z <= maxZ; z++) {
            var chunk = level.getChunkSource().getChunkNow(x, z);
            if (chunk == null) return "unloaded_chunk";
            for (var blockEntity : chunk.getBlockEntities().values()) {
                if (blockEntity instanceof PulsingHeartBlockEntity && Vec3.atCenterOf(blockEntity.getBlockPos()).distanceToSqr(center) <= 48D * 48D) return "near_heart";
            }
        }
        return "ok";
    }
}
