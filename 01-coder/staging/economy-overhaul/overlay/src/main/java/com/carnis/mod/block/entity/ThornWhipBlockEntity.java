package com.carnis.mod.block.entity;

import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.init.ModBlockEntities;
import com.carnis.mod.init.ModParticles;
import com.carnis.mod.init.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import software.bernie.geckolib.animatable.GeoBlockEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Шипастая Плета: живой хлыст улья. Раз в 3 секунды бьёт всех враждебных
 * (не ульевых) мобов в радиусе конфига (по умолчанию 4 блока) уроном
 * (по умолчанию 2.5), замедлением и отбросом от плети.
 *
 * <p>Исключение (2026-11-29): добыча, зарезервированная желудочным
 * бассейном или Бездной Пастью (идёт к ним на заклание), плетью не
 * бьётся — иначе органы переваривания не могут добрать мобов для
 * метаморфозы Сердца. См. {@link com.carnis.mod.block.entity.StomachPoolBlockEntity#isReservedForDigestion}.
 */
public final class ThornWhipBlockEntity extends BlockEntity implements GeoBlockEntity {
    private com.carnis.mod.economy.HiveNodeIdentity economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.unboundBlock();
    public boolean economicIdentityValid() { return economicIdentity.isValid(); }
    public java.util.UUID economicHiveId() { return economicIdentity.hive(); }
    public java.util.UUID economicInstanceId() { return economicIdentity.instance(); }
    public boolean bindEconomicIdentity(java.util.UUID hive, java.util.UUID instance) {
        if (!economicIdentity.bind(hive, instance)) return false;
        setChanged(); return true;
    }
    @Override protected void saveAdditional(net.minecraft.nbt.CompoundTag tag) { super.saveAdditional(tag); economicIdentity.write(tag); }
    @Override public void load(net.minecraft.nbt.CompoundTag tag) { super.load(tag); economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.readBlock(tag); }

    private static final RawAnimation IDLE_ANIMATION = RawAnimation.begin()
            .thenLoop("animation.barbed_whip.idle");
    private static final RawAnimation LASH_ATTACK = RawAnimation.begin()
            .thenPlay("animation.barbed_whip.lash_attack");
    private final AnimatableInstanceCache animationCache = GeckoLibUtil.createInstanceCache(this);
    private static final int WHIP_INTERVAL_TICKS = 60;
    private int cooldown = WHIP_INTERVAL_TICKS / 2;

    public ThornWhipBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.THORN_WHIP.get(), pos, state);
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() { return animationCache; }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "idle", 0,
                state -> state.setAndContinue(IDLE_ANIMATION)));
        controllers.add(new AnimationController<>(this, "action", 0,
                state -> PlayState.STOP)
                .triggerableAnim("lash_attack", LASH_ATTACK));
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, ThornWhipBlockEntity whip) {
        if (!(level instanceof ServerLevel server)) return;
        if (whip.cooldown > 0) { whip.cooldown--; return; }
        whip.cooldown = WHIP_INTERVAL_TICKS;
        if (!com.carnis.mod.block.HiveMultipart.whipFunctional(server,pos)) return;

        int radius = CarnisConfig.SERVER.thornWhipRadius.get();
        double damage = CarnisConfig.SERVER.thornWhipDamage.get();
        Vec3 center = Vec3.atCenterOf(pos);
        AABB area = AABB.ofSize(center, radius * 2.0D, radius * 2.0D, radius * 2.0D);
        boolean struck = false;
        for (Mob mob : server.getEntitiesOfClass(Mob.class, area, m ->
                m.isAlive() && !m.isRemoved() && !NeuralMossBlock.isHive(m)
                        && !(m instanceof com.carnis.mod.entity.HivemindLinkedMob))) {
            // Добыча, зарезервированная бассейном/пастью, плетью не бьётся:
            // Улей ждёт её в желудочный орган, и плеть по дороге это не отменяет (2026-11-29).
            if (com.carnis.mod.block.entity.StomachPoolBlockEntity.isReservedForDigestion(server, mob)) continue;
            if (mob.position().distanceToSqr(center) > (double) radius * radius) continue;
            mob.hurt(server.damageSources().generic(), (float) damage);
            mob.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 1));
            Vec3 away = mob.position().subtract(center);
            double horizontal = Math.sqrt(away.x * away.x + away.z * away.z);
            if (horizontal > 0.001D) {
                double knockback = 0.55D / horizontal;
                mob.push(away.x * knockback, 0.3D, away.z * knockback);
            } else {
                mob.push(0.0D, 0.3D, 0.0D);
            }
            mob.hurtMarked = true;
            struck = true;
        }
        if (!struck) return;
        whip.triggerAnim("action", "lash_attack");
        for (int i = 0; i < 18; i++) {
            double angle = Math.PI * 2.0D * i / 18.0D;
            server.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                    pos.getX() + 0.5D, pos.getY() + 0.8D, pos.getZ() + 0.5D,
                    0, Math.cos(angle) * 0.22D, 0.05D, Math.sin(angle) * 0.22D, 1.0D);
        }
        server.playSound(null, pos, ModSounds.ORGANIC_CREAK.get(), SoundSource.BLOCKS, 1.0F, 0.8F);
    }
}
