package com.carnis.mod.block.entity;

import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.capability.infection.PlayerInfectionApi;
import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.event.InfectionHandler;
import com.carnis.mod.init.ModBlockEntities;
import com.carnis.mod.init.ModParticles;
import com.carnis.mod.item.NeuroResonatorHelmetItem;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import software.bernie.geckolib.animatable.GeoBlockEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Сердце Нервного Купола — улучшенный Нервный Столп: тот же пульс,
 * купол вместо столпа. Радиус конфигурируется (по умолчанию 24),
 * союзники Улья получают регенерацию II и сопротивление, игроки-чужие —
 * утомление II. Тогглы те же, что у Столпа.
 */
public final class NerveDomeCoreBlockEntity extends BlockEntity implements GeoBlockEntity {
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
            .thenLoop("animation.nerve_dome.idle");
    private final AnimatableInstanceCache animationCache = GeckoLibUtil.createInstanceCache(this);
    private static final int AURA_INTERVAL_TICKS = 40;
    private static final int EFFECT_DURATION_TICKS = 60;
    private static final int EFFECT_REFRESH_THRESHOLD_TICKS = 40;
    private int tickCounter;

    public NerveDomeCoreBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.NERVE_DOME_CORE.get(), pos, state);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, NerveDomeCoreBlockEntity core) {
        if (!(level instanceof ServerLevel server)) return;
        boolean buffsEnabled = CarnisConfig.SERVER.nervePillarBuffsEnabled.get();
        boolean debuffsEnabled = CarnisConfig.SERVER.nervePillarDebuffsEnabled.get();
        if (!buffsEnabled && !debuffsEnabled) return;
        core.tickCounter++;
        // Damaged or unloaded multipart structures cannot project effects.
        if (core.tickCounter % 20 == 0 && !com.carnis.mod.block.HiveMultipart.domeFunctional(server,pos)) return;
        if (core.tickCounter % AURA_INTERVAL_TICKS == 0) {
            int radius = CarnisConfig.SERVER.nerveDomeRadius.get();
            core.applyAura(server, pos, radius, buffsEnabled, debuffsEnabled);
        }
        if (core.tickCounter % 20 == 0) {
            Vec3 center = Vec3.atCenterOf(pos);
            double angle = server.getGameTime() * 0.06D;
            for (int i = 0; i < 6; i++) {
                double a = angle + Math.PI * 2.0D * i / 6.0D;
                server.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                        center.x + Math.cos(a) * 0.85D, center.y + 0.2D, center.z + Math.sin(a) * 0.85D,
                        0, 0.0D, 0.015D, 0.0D, 1.0D);
            }
            server.sendParticles(ParticleTypes.ELECTRIC_SPARK,
                    center.x, center.y + 0.55D, center.z, 1, 0.12D, 0.1D, 0.12D, 0.01D);
        }
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() { return animationCache; }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "fibers", 0,
                state -> state.setAndContinue(IDLE_ANIMATION)));
    }

    private void applyAura(ServerLevel level, BlockPos pos, int radius, boolean buffsEnabled, boolean debuffsEnabled) {
        Vec3 center = Vec3.atCenterOf(pos);
        double radiusSquared = (double) radius * radius;
        AABB area = AABB.ofSize(center, radius * 2.0D, radius * 2.0D, radius * 2.0D);
        for (LivingEntity entity : level.getEntitiesOfClass(LivingEntity.class, area,
                candidate -> candidate.isAlive() && !candidate.isSpectator()
                        && candidate.distanceToSqr(center) <= radiusSquared)) {
            boolean hiveAlly = NeuralMossBlock.isHive(entity)
                    || entity instanceof Mob mob && InfectionHandler.isInfected(mob);
            if (buffsEnabled && hiveAlly && !(entity instanceof Player)) {
                maintainEffect(entity, MobEffects.REGENERATION, 1);   // II — лучше столпа
                maintainEffect(entity, MobEffects.DAMAGE_RESISTANCE, 0);
            }
            if (debuffsEnabled && entity instanceof Player player
                    && !NeuralMossBlock.isHive(player)
                    && !PlayerInfectionApi.isAssimilated(player)
                    && !NeuroResonatorHelmetItem.isEquipped(player)) {
                maintainEffect(player, MobEffects.DIG_SLOWDOWN, 1);   // II — сильнее столпа
            }
        }
    }

    private static void maintainEffect(LivingEntity entity, MobEffect effect, int amplifier) {
        MobEffectInstance existing = entity.getEffect(effect);
        if (existing != null && existing.getAmplifier() == amplifier
                && existing.getDuration() > EFFECT_REFRESH_THRESHOLD_TICKS) return;
        entity.addEffect(new MobEffectInstance(effect, EFFECT_DURATION_TICKS, amplifier));
    }
}
