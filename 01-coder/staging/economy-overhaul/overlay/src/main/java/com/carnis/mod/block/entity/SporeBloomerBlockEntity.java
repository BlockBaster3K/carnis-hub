package com.carnis.mod.block.entity;

import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.init.ModBlockEntities;
import com.carnis.mod.init.ModItems;
import com.carnis.mod.init.ModParticles;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.animatable.GeoBlockEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.core.object.PlayState;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Споровик — единый анимированный ГеккоЛиб-блок Спорового Исполина
 * (ТЗ заказчика 2026-12-01; заменяет процедурный столб из живой плоти).
 *
 * <p>Поведение (ТЗ §4): каждые 120 тиков блок выстреливает анимацией
 * {@code animation.spore_bloomer.spore_eruption}; на 16–20 тике анимации над
 * вершиной жерла поднимается шлейф {@code miasma_cloud} + {@code spore_drift};
 * врагам Улья в радиусе 12 блоков накладывается «Споровое удушье»
 * (Wither I, 5 с; игрокам — только без шлема и без респиратора, 3 с).
 *
 * <p>Росток спор, на месте которого Споровик вырос, при мутации полностью
 * перезаписывается этим блоком (см. {@code BroodLarvaEntity}).
 */
public final class SporeBloomerBlockEntity extends BlockEntity implements GeoBlockEntity {
    private com.carnis.mod.economy.HiveNodeIdentity economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.unboundBlock();
    public boolean economicIdentityValid() { return economicIdentity.isValid(); }
    public java.util.UUID economicHiveId() { return economicIdentity.hive(); }
    public java.util.UUID economicInstanceId() { return economicIdentity.instance(); }
    public boolean bindEconomicIdentity(java.util.UUID hive, java.util.UUID instance) {
        if (!economicIdentity.bind(hive, instance)) return false;
        setChanged(); return true;
    }
    private static final RawAnimation IDLE_ANIMATION = RawAnimation.begin()
            .thenLoop("animation.spore_bloomer.idle");
    private static final RawAnimation ERUPTION_ANIMATION = RawAnimation.begin()
            .thenPlay("animation.spore_bloomer.spore_eruption");

    /** Геометрия: 60.1 воксел = 3.756 блока; жерло — над вершиной. */
    public static final double VENT_HEIGHT = 3.76D;
    private static final int MIN_ERUPTION_COOLDOWN = 120;
    private static final int MAX_ERUPTION_COOLDOWN = 120;
    /** Выброс на 18-м тике анимации (в окне 16–20 по ТЗ). */
    private static final int ERUPTION_BURST_TICK = 18;
    private static final int CHOKING_RADIUS = 12;
    private static final String COOLDOWN_TAG = "EruptionCooldown";
    private static final String PENDING_TAG = "PendingBurstTicks";

    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    /** Тиков до следующей эрупции. После постановки — короткий разбег, чтобы блок не "выстрелил" мгновенно. */
    private int eruptionCooldown = (MIN_ERUPTION_COOLDOWN + MAX_ERUPTION_COOLDOWN) / 2;
    /** Тиков до выброса частиц/удушья после старта анимации; -1 — выброс не запланирован. */
    private int pendingBurstTicks = -1;

    public SporeBloomerBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.SPORE_BLOOMER.get(), pos, state);
    }

    @Override
    public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }

    @Override
    public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "idle", 0,
                state -> state.setAndContinue(IDLE_ANIMATION)));
        controllers.add(new AnimationController<>(this, "action", 0,
                state -> PlayState.STOP)
                .triggerableAnim("spore_eruption", ERUPTION_ANIMATION));
    }

    @Override
    protected void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag);
        economicIdentity.write(tag);
        tag.putInt(COOLDOWN_TAG, eruptionCooldown);
        tag.putInt(PENDING_TAG, pendingBurstTicks);
    }

    @Override
    public void load(CompoundTag tag) {
        super.load(tag);
        economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.readBlock(tag);
        eruptionCooldown = Math.max(0, tag.getInt(COOLDOWN_TAG));
        pendingBurstTicks = tag.contains(PENDING_TAG) ? tag.getInt(PENDING_TAG) : -1;
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, SporeBloomerBlockEntity bloomer) {
        if (!(level instanceof ServerLevel server)) return;

        if (bloomer.pendingBurstTicks > 0) {
            bloomer.pendingBurstTicks--;
            if (bloomer.pendingBurstTicks == 0) {
                bloomer.eruptionBurst(server, pos);
            }
            bloomer.setChanged();
        }

        if (bloomer.eruptionCooldown > 0 && --bloomer.eruptionCooldown > 0) return;
        bloomer.eruptionCooldown = MIN_ERUPTION_COOLDOWN
                + server.random.nextInt(MAX_ERUPTION_COOLDOWN - MIN_ERUPTION_COOLDOWN + 1);
        bloomer.pendingBurstTicks = ERUPTION_BURST_TICK;
        bloomer.setChanged();
        bloomer.triggerAnim("action", "spore_eruption");
    }

    /** Шлейф жерла + «Споровое удушье» врагам Улья в радиусе {@value #CHOKING_RADIUS} блоков. */
    private void eruptionBurst(ServerLevel server, BlockPos pos) {
        com.carnis.mod.world.SporeAirData.emit(server, pos, 10);
        double ventX = pos.getX() + 0.5D;
        double ventY = pos.getY() + VENT_HEIGHT;
        double ventZ = pos.getZ() + 0.5D;
        server.sendParticles(ModParticles.MIASMA_CLOUD.get(),
                ventX, ventY, ventZ, 14,
                0.4D, 0.3D, 0.4D, 0.02D);
        server.sendParticles(ModParticles.SPORE_DRIFT.get(),
                ventX, ventY + 0.25D, ventZ, 18,
                0.55D, 0.25D, 0.55D, 0.04D);

        Vec3 center = Vec3.atCenterOf(pos);
        AABB area = AABB.ofSize(center, CHOKING_RADIUS * 2.0D, CHOKING_RADIUS * 2.0D, CHOKING_RADIUS * 2.0D);
        double radiusSqr = (double) CHOKING_RADIUS * CHOKING_RADIUS;
        // Мобы, не принадлежащие Улью (как у Шипастой Плети), душатся От Wither I.
        for (Mob mob : server.getEntitiesOfClass(Mob.class, area, m ->
                m.isAlive() && !m.isRemoved()
                        && !NeuralMossBlock.isHive(m)
                        && !(m instanceof com.carnis.mod.entity.HivemindLinkedMob))) {
            if (mob.position().distanceToSqr(center) > radiusSqr) continue;
            mob.addEffect(new MobEffectInstance(MobEffects.WITHER, 100, 0));
        }
        // Игроки без шлема и без респиратора — как у спорового морка купола.
        for (Player player : server.getEntitiesOfClass(Player.class, area, p ->
                p.isAlive() && !p.isCreative() && !p.isSpectator() && !NeuralMossBlock.isHive(p))) {
            if (player.position().distanceToSqr(center) > radiusSqr) continue;
            ItemStack head = player.getInventory().armor.get(3);
            boolean filter = head.is(ModItems.RESPIRATOR.get());
            boolean helmet = head.getItem() instanceof ArmorItem armor && armor.getType() == ArmorItem.Type.HELMET;
            if (!filter && !helmet) {
                player.addEffect(new MobEffectInstance(MobEffects.WITHER, 60, 0, true, false));
            }
        }
    }
}
