package com.carnis.mod.entity.ai;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Items;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;

/**
 * Brood Juggernaut: таран. С 6–16 блоков — короткий телеграф (ram_charge),
 * затем рывок с двойной скоростью: на пути сокрушает листву/доски/заборы
 * (без дропов). При касании цели: удар атрибутным уроном, подброс вверх
 * на 1.1 и отбрасывание на 2.4 по горизонтали (трактовка «8b», см. отчёт),
 * перезарядка щита 5 с. Кулдаун 8 с.
 */
public final class SiegeRamGoal extends Goal {
    private static final int WINDUP_TICKS = 8;
    private static final int RUN_TICKS = 24;
    private static final int COOLDOWN_TICKS = 160;
    private final com.carnis.mod.entity.SecondWaveInfectedEntity juggernaut;
    private int windup;
    private int runTicks;
    private boolean charging;
    private int cooldown;

    public SiegeRamGoal(com.carnis.mod.entity.SecondWaveInfectedEntity juggernaut) {
        this.juggernaut = juggernaut;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK, Flag.JUMP));
    }

    @Override
    public boolean canUse() {
        if (cooldown > 0) cooldown--;
        LivingEntity target = juggernaut.getTarget();
        return cooldown == 0 && !charging && target != null && target.isAlive()
                && HiveSwarmCoordinator.validTarget(juggernaut, target)
                && juggernaut.onGround()
                && juggernaut.distanceToSqr(target) >= 36.0D
                && juggernaut.distanceToSqr(target) <= 256.0D;
    }

    @Override
    public boolean canContinueToUse() {
        LivingEntity target = juggernaut.getTarget();
        return charging && target != null && target.isAlive() && runTicks < RUN_TICKS;
    }

    @Override
    public void start() {
        charging = true;
        windup = WINDUP_TICKS;
        runTicks = 0;
        juggernaut.getNavigation().stop();
        juggernaut.triggerAnim("action", "ram_charge");
    }

    @Override
    public void stop() {
        charging = false;
        juggernaut.setSprinting(false);
        juggernaut.getNavigation().stop();
    }

    @Override
    public void tick() {
        LivingEntity target = juggernaut.getTarget();
        if (target == null) return;
        juggernaut.getLookControl().setLookAt(target, 45.0F, 45.0F);
        if (windup > 0) {
            juggernaut.getNavigation().stop();
            windup--;
            return;
        }
        runTicks++;
        juggernaut.setSprinting(true);
        juggernaut.getNavigation().moveTo(target, 2.1D);
        smashPath();
        Vec3 delta = target.position().subtract(juggernaut.position());
        if (delta.lengthSqr() <= 5.29D) {
            impact(target);
            charging = false;
            cooldown = COOLDOWN_TICKS;
        }
    }

    private void smashPath() {
        if (!(juggernaut.level() instanceof ServerLevel server)) return;
        Vec3 look = juggernaut.getLookAngle();
        Vec3 forward = new Vec3(look.x, 0.0D, look.z);
        if (forward.lengthSqr() < 1.0E-8D) return;
        forward = forward.normalize();
        BlockPos front = BlockPos.containing(juggernaut.position().add(forward.scale(1.4D)));
        for (int dy = 0; dy <= 1; dy++) {
            BlockPos pos = front.above(dy);
            var state = server.getBlockState(pos);
            if (state.is(BlockTags.LEAVES) || state.is(BlockTags.PLANKS)
                    || state.is(BlockTags.FENCES) || state.is(BlockTags.FENCE_GATES)) {
                server.destroyBlock(pos, false);
                server.sendParticles(ParticleTypes.CRIT, pos.getX() + 0.5D, pos.getY() + 0.5D,
                        pos.getZ() + 0.5D, 4, 0.3D, 0.3D, 0.3D, 0.05D);
            }
        }
    }

    private void impact(LivingEntity target) {
        if (!(juggernaut.level() instanceof ServerLevel server)) return;
        Vec3 direction = target.position().subtract(juggernaut.position());
        double horizontal = Math.sqrt(direction.x * direction.x + direction.z * direction.z);
        if (horizontal < 1.0E-4D) {
            direction = new Vec3(0.0D, 0.0D, 1.0D);
            horizontal = 1.0D;
        }
        double nx = direction.x / horizontal;
        double nz = direction.z / horizontal;
        float damage = (float) juggernaut.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.ATTACK_DAMAGE);
        target.hurt(server.damageSources().mobAttack(juggernaut), damage);
        target.setDeltaMovement(nx * 2.4D, 1.1D, nz * 2.4D);
        target.hurtMarked = true;
        if (target instanceof Player player) {
            player.getCooldowns().addCooldown(Items.SHIELD, 100);
            player.stopUsingItem();
        }
        juggernaut.swing(InteractionHand.MAIN_HAND);
        juggernaut.triggerAnim("action", "gore_buck");
        server.sendParticles(ParticleTypes.CRIT, target.getX(), target.getY() + 0.5D, target.getZ(),
                14, 0.35D, 0.4D, 0.35D, 0.1D);
    }
}
