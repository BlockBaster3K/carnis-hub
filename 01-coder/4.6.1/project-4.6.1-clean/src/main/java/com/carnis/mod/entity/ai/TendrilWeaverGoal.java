package com.carnis.mod.entity.ai;

import com.carnis.mod.init.ModEffects;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.phys.Vec3;

import java.util.EnumSet;
import java.util.List;

/**
 * Tendril Weaver: раз в 8 с испускает линию шипастых щупалец в сторону цели
 * (до 8 блоков): все не-ульянцы рядом с линией (±1.2 блока) парализуются
 * на 2 с. Без спавна новых сущностей — линия рисуется частицами.
 */
public final class TendrilWeaverGoal extends Goal {
    private static final int COOLDOWN_TICKS = 160;
    private static final double RANGE = 8.0D;
    private static final double LINE_HALF_WIDTH = 1.2D;
    private final com.carnis.mod.entity.SecondWaveInfectedEntity weaver;
    private int cooldown = 80;

    public TendrilWeaverGoal(com.carnis.mod.entity.SecondWaveInfectedEntity weaver) {
        this.weaver = weaver;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = weaver.getTarget();
        return target != null && target.isAlive()
                && HiveSwarmCoordinator.validTarget(weaver, target)
                && weaver.distanceToSqr(target) <= (RANGE + 2.0D) * (RANGE + 2.0D);
    }

    @Override
    public boolean canContinueToUse() {
        return canUse();
    }

    @Override
    public void tick() {
        LivingEntity target = weaver.getTarget();
        if (target == null || !target.isAlive()) return;
        weaver.getLookControl().setLookAt(target, 30.0F, 30.0F);
        if (cooldown > 0) {
            cooldown--;
            return;
        }
        if (!weaver.hasLineOfSight(target)) return;
        if (!(weaver.level() instanceof ServerLevel server)) return;
        Vec3 start = weaver.getEyePosition().subtract(0.0D, 0.4D, 0.0D);
        Vec3 delta = target.position().subtract(weaver.position());
        Vec3 horizontal = new Vec3(delta.x, 0.0D, delta.z);
        double length = horizontal.length();
        if (length < 1.0E-4D) return;
        Vec3 dir = horizontal.normalize();
        double reach = Math.min(length, RANGE);
        cooldown = COOLDOWN_TICKS;
        weaver.triggerAnim("action", "cast_tendrils");
        weaver.swing(net.minecraft.world.InteractionHand.MAIN_HAND);
        for (int i = 0; i <= (int) (reach * 2.0D); i++) {
            Vec3 p = start.add(dir.scale(i * 0.5D)).add(0.0D, 0.15D + Math.sin(i * 0.9D) * 0.15D, 0.0D);
            server.sendParticles(ParticleTypes.CRIMSON_SPORE, p.x, p.y, p.z, 2,
                    0.12D, 0.08D, 0.12D, 0.0D);
        }
        List<LivingEntity> caught = server.getEntitiesOfClass(LivingEntity.class,
                weaver.getBoundingBox().inflate(RANGE, 2.0D, RANGE),
                candidate -> candidate != weaver && candidate.isAlive()
                        && !com.carnis.mod.block.NeuralMossBlock.isHive(candidate));
        for (LivingEntity victim : caught) {
            Vec3 toVictim = victim.position().subtract(weaver.position());
            double along = toVictim.x * dir.x + toVictim.z * dir.z;
            if (along < 0.0D || along > reach) continue;
            Vec3 closest = new Vec3(weaver.getX() + dir.x * along, victim.getY(), weaver.getZ() + dir.z * along);
            double dx = victim.getX() - closest.x;
            double dz = victim.getZ() - closest.z;
            if (dx * dx + dz * dz > LINE_HALF_WIDTH * LINE_HALF_WIDTH) continue;
            victim.addEffect(new MobEffectInstance(ModEffects.PARALYSIS.get(), 40, 0));
        }
    }
}
