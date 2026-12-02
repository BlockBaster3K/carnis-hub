package com.carnis.mod.entity.ai;

import com.carnis.mod.init.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

/**
 * Rift Stalker: раз в 5 секунд перебрасывает себя к цели (2–4.5 блока от неё),
 * если цель дальше 6 блоков. Частицы портала и звук вместо «вспышки эндермена».
 * Кулдаун хранится в persistent data, поэтому переживает перезаход игрока.
 */
public final class RiftTeleportGoal extends Goal {
    private static final int COOLDOWN_TICKS = 100;
    private static final String LAST_TELEPORT_AT = "carnis:rift_teleport_at";
    private final com.carnis.mod.entity.SecondWaveInfectedEntity stalker;

    public RiftTeleportGoal(com.carnis.mod.entity.SecondWaveInfectedEntity stalker) {
        this.stalker = stalker;
        setFlags(EnumSet.of(Flag.MOVE));
    }

    private long lastTeleportAt() {
        return stalker.getPersistentData().getLong(LAST_TELEPORT_AT);
    }

    @Override
    public boolean canUse() {
        LivingEntity target = stalker.getTarget();
        return target != null && target.isAlive()
                && HiveSwarmCoordinator.validTarget(stalker, target)
                && stalker.distanceToSqr(target) > 36.0D
                && stalker.level().getGameTime() - lastTeleportAt() >= COOLDOWN_TICKS;
    }

    @Override
    public boolean canContinueToUse() {
        return false;
    }

    @Override
    public void start() {
        LivingEntity target = stalker.getTarget();
        if (target == null || !(stalker.level() instanceof ServerLevel server)) return;
        Vec3 from = stalker.position();
        for (int attempt = 0; attempt < 16; attempt++) {
            double angle = stalker.getRandom().nextDouble() * Math.PI * 2.0D;
            double radius = 2.0D + stalker.getRandom().nextDouble() * 2.5D;
            double x = target.getX() + Math.cos(angle) * radius;
            double z = target.getZ() + Math.sin(angle) * radius;
            BlockPos pos = BlockPos.containing(x, target.getY(), z);
            if (server.getBlockState(pos).isSolidRender(server, pos)
                    || !server.getBlockState(pos.above()).isAir()
                    || !server.getBlockState(pos.above(2)).isAir()) continue;
            server.sendParticles(ParticleTypes.PORTAL, from.x, from.y + 1.0D, from.z,
                    24, 0.3D, 0.6D, 0.3D, 0.2D);
            stalker.moveTo(x, pos.getY(), z, stalker.getYRot(), 0.0F);
            stalker.setDeltaMovement(0.0D, 0.0D, 0.0D);
            stalker.fallDistance = 0.0F;
            server.sendParticles(ParticleTypes.PORTAL, stalker.getX(), stalker.getY() + 1.0D, stalker.getZ(),
                    24, 0.3D, 0.6D, 0.3D, 0.2D);
            server.playSound(null, stalker.blockPosition(), ModSounds.INFECTED_ENDERMAN_AMBIENT.get(),
                    SoundSource.HOSTILE, 1.2F, 0.7F);
            stalker.getPersistentData().putLong(LAST_TELEPORT_AT, server.getGameTime());
            return;
        }
        // Не нашли площадку — откладываем на секунду, не спамим попытками.
        stalker.getPersistentData().putLong(LAST_TELEPORT_AT, server.getGameTime() - COOLDOWN_TICKS + 20);
    }

    @Override
    public void stop() {
        stalker.getNavigation().stop();
    }
}
