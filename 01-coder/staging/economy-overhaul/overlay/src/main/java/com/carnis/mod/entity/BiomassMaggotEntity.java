package com.carnis.mod.entity;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.FleshBulbBlock;
import com.carnis.mod.ecology.MaggotForaging;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.init.ModItemTags;
import com.carnis.mod.init.ModParticles;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraftforge.event.ForgeEventFactory;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.phys.AABB;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.EnumSet;
import java.util.List;

public final class BiomassMaggotEntity extends Monster implements GeoEntity, HivemindLinkedMob {
    public static final String FED_COUNT = "carnis:fed_count";
    private static final String FLESH_TICKS = "carnis:flesh_ticks";
    private static final TagKey<Block> BURROWABLE = TagKey.create(Registries.BLOCK,
            new ResourceLocation(CarnisMod.MOD_ID, "burrowable"));
    private static final EntityDataAccessor<Integer> ACTION = SynchedEntityData.defineId(
            BiomassMaggotEntity.class, EntityDataSerializers.INT);
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.biomass_maggot.idle");
    private static final RawAnimation CRAWL = RawAnimation.begin().thenLoop("animation.biomass_maggot.crawl");
    private static final RawAnimation EAT = RawAnimation.begin().thenLoop("animation.biomass_maggot.eat");
    private static final RawAnimation BURROW = RawAnimation.begin().thenLoop("animation.biomass_maggot.burrow");
    private static final List<BlockPos> SEARCH_OFFSETS = buildOffsets();
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);

    // The travel goal hands off a reached block to the stationary work goal.
    private BlockPos pendingTarget;
    private WorkType pendingType;
    private int meatSearchCooldown;
    private BlockPos rejectedBurrowSite;
    private int rejectedBurrowUntil;

    private enum WorkType { EAT, BURROW }

    public BiomassMaggotEntity(EntityType<? extends Monster> type, Level level) {
        super(type, level);
    }

    @Override protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(ACTION, 0);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes().add(Attributes.MAX_HEALTH, 10.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.18D);
    }

    @Override protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(1, new WorkGoal());
        goalSelector.addGoal(2, new BurrowGoal());
        goalSelector.addGoal(3, new EatRemainsGoal());
        goalSelector.addGoal(4, new EatMeatGoal());
        goalSelector.addGoal(5, new WaterAvoidingRandomStrollGoal(this, 0.8D));
    }

    @Override protected void customServerAiStep() {
        BlockPos belowPos = blockPosition().below();
        int previous = getPersistentData().getInt(FLESH_TICKS);
        int ticks = previous;
        if (previous < 1200 && level().isLoaded(belowPos)) {
            BlockState below = level().getBlockState(belowPos);
            ticks = below.is(ModBlocks.LIVING_FLESH.get()) || below.is(ModBlocks.OSSIFIED_FLESH.get())
                    ? Math.min(1200, previous + 1) : 0;
        }
        getPersistentData().putInt(FLESH_TICKS, Math.min(1200, ticks));
        super.customServerAiStep();
    }

    private boolean readyToBurrow() {
        return getPersistentData().getInt(FED_COUNT) >= 2 || getPersistentData().getInt(FLESH_TICKS) >= 1200;
    }

    private static boolean isSafeBurrowMaterial(BlockState state) {
        return state.is(ModBlocks.LIVING_FLESH.get()) || state.is(ModBlocks.OSSIFIED_FLESH.get())
                || state.is(Blocks.DIRT) || state.is(Blocks.GRASS_BLOCK) || state.is(Blocks.PODZOL)
                || state.is(Blocks.MYCELIUM) || state.is(Blocks.MUD) || state.is(Blocks.SAND)
                || state.is(Blocks.GRAVEL) || state.is(Blocks.MOSS_BLOCK);
    }

    private boolean validTarget(WorkType type, BlockPos pos) {
        if (type == null || pos == null || !(level() instanceof ServerLevel server)
                || server.isOutsideBuildHeight(pos) || !server.hasChunkAt(pos)) return false;
        if (type == WorkType.EAT) {
            return !readyToBurrow() && com.carnis.mod.world.HiveRemainsSettlement.mayConsume(server, this, pos);
        }
        BlockPos ground = pos.below();
        if (!readyToBurrow() || server.isOutsideBuildHeight(ground) || !server.hasChunkAt(ground)
                || !server.isEmptyBlock(pos)) return false;
        BlockState floor = server.getBlockState(ground);
        BlockState bulb = ModBlocks.FLESH_BULB.get().defaultBlockState().setValue(FleshBulbBlock.HANGING, false);
        return floor.is(BURROWABLE) && isSafeBurrowMaterial(floor)
                && floor.isFaceSturdy(server, ground, Direction.UP) && bulb.canSurvive(server, pos);
    }

    private boolean mayWork() {
        return isAlive() && level() instanceof ServerLevel server
                && ForgeEventFactory.getMobGriefingEvent(server, this);
    }

    private boolean closeTo(BlockPos pos) {
        return pos != null && distanceToSqr(pos.getX() + 0.5D, pos.getY(), pos.getZ() + 0.5D) <= 1.7D;
    }

    private void queueWork(WorkType type, BlockPos pos) {
        pendingType = type;
        pendingTarget = pos.immutable();
    }

    private void clearPendingWork() {
        pendingTarget = null;
        pendingType = null;
    }

    @Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "locomotion", 2, state -> state.setAndContinue(
                entityData.get(ACTION) == 1 ? EAT : entityData.get(ACTION) == 2 ? BURROW : state.isMoving() ? CRAWL : IDLE)));
    }

    @Override public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }

    // Precomputed once. Each search attempt checks at most 256 positions, five ticks apart.
    private static List<BlockPos> buildOffsets() {
        List<BlockPos> offsets = new ArrayList<>();
        for (int x = -16; x <= 16; x++) for (int y = -16; y <= 16; y++) for (int z = -16; z <= 16; z++)
            if (x * x + y * y + z * z <= 256) offsets.add(new BlockPos(x, y, z));
        offsets.sort(Comparator.comparingInt(p -> p.getX() * p.getX() + p.getY() * p.getY() + p.getZ() * p.getZ()));
        return List.copyOf(offsets);
    }

    private abstract class SearchGoal extends Goal {
        private final WorkType type;
        private BlockPos target;
        private BlockPos anchor;
        private int cursor;
        private int searchCooldown;
        private int elapsed;

        SearchGoal(WorkType type) {
            this.type = type;
            setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
        }

        private boolean isValidTarget(BlockPos pos) {
            if (!validTarget(type, pos)) return false;
            if (type != WorkType.BURROW || !(level() instanceof ServerLevel server)) return true;
            if (pos.equals(rejectedBurrowSite) && tickCount < rejectedBurrowUntil) return false;
            var id = com.carnis.mod.economy.HiveNodeIdentity.readEntity(getPersistentData(), getUUID());
            if (!id.isValid()) return false;
            if (!id.isBound()) return com.carnis.mod.economy.LegacyMemberFence.allowed(server, BiomassMaggotEntity.this)
                    && com.carnis.mod.economy.DestructionFence.allowed(server, pos)
                    && com.carnis.mod.economy.DestructionFence.allowed(server, pos.below());
            BlockState bulb = ModBlocks.FLESH_BULB.get().defaultBlockState().setValue(FleshBulbBlock.HANGING, false);
            return com.carnis.mod.economy.BulbConstructionEconomy.mayBuild(server, pos, BiomassMaggotEntity.this, bulb);
        }
        private boolean allowed() { return type == WorkType.BURROW ? readyToBurrow() : !readyToBurrow(); }

        private BlockPos findTarget(ServerLevel server) {
            if (anchor == null || anchor.distSqr(blockPosition()) > 4) {
                anchor = blockPosition();
                cursor = 0;
            }
            int end = Math.min(cursor + 256, SEARCH_OFFSETS.size());
            while (cursor < end) {
                BlockPos pos = anchor.offset(SEARCH_OFFSETS.get(cursor++));
                if (!server.isOutsideBuildHeight(pos) && server.hasChunkAt(pos) && isValidTarget(pos)) return pos;
            }
            if (cursor >= SEARCH_OFFSETS.size()) { cursor = 0; anchor = blockPosition(); }
            return null;
        }

        @Override public boolean canUse() {
            if (!(level() instanceof ServerLevel server) || pendingTarget != null || !allowed()
                    || tickCount < searchCooldown || !mayWork()) return false;
            searchCooldown = tickCount + 5;
            target = findTarget(server);
            return target != null;
        }

        @Override public boolean canContinueToUse() {
            boolean valid = target != null && level().isLoaded(target) && isValidTarget(target)
                    && allowed() && mayWork() && elapsed < 400;
            // Navigation can finish between AI ticks; transfer a reached target before stopping.
            if (valid && getNavigation().isDone() && closeTo(target)) queueWork(type, target);
            return valid && !getNavigation().isDone();
        }

        @Override public void start() {
            elapsed = 0;
            if (target == null || !level().isLoaded(target) || !isValidTarget(target) || !mayWork()) {
                stop();
                return;
            }
            if (closeTo(target)) {
                queueWork(type, target);
                stop();
            } else {
                getNavigation().moveTo(target.getX() + 0.5D, target.getY(), target.getZ() + 0.5D, 0.8D);
            }
        }

        @Override public void stop() {
            target = null;
            getNavigation().stop();
            entityData.set(ACTION, 0);
            anchor = null;
            cursor = 0;
        }

        @Override public boolean requiresUpdateEveryTick() { return true; }

        private boolean approach() {
            if (this.target == null) return false;
            if (closeTo(target)) return true;
            if (elapsed % 10 == 0)
                getNavigation().moveTo(target.getX() + 0.5D, target.getY(), target.getZ() + 0.5D, 0.8D);
            return false;
        }

        @Override public void tick() {
            if (target == null || !level().isLoaded(target) || !isValidTarget(target) || !mayWork()) {
                stop();
                return;
            }
            elapsed++;
            if (approach()) {
                queueWork(type, target);
                stop();
            }
        }
    }

    private final class EatRemainsGoal extends SearchGoal {
        EatRemainsGoal() { super(WorkType.EAT); }
    }

    /** Активный поиск сырого (и готового) мяса на земле — не только останки. */
    private final class EatMeatGoal extends Goal {
        private static final double SEARCH_RADIUS = 8.0D;
        private static final double EAT_DISTANCE_SQR = 1.7D;
        private static final int EAT_TICKS = 40;
        private ItemEntity target;
        private int elapsed;
        private int fedTicks;

        EatMeatGoal() { setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK)); }

        private boolean valid(ItemEntity item) {
            return item != null && item.isAlive() && !item.getItem().isEmpty()
                    && MaggotForaging.isEdibleMeat(item.getItem()) && isAlive();
        }

        private ItemEntity findNearestMeat(ServerLevel server) {
            ItemEntity best = null;
            double bestDist = Double.MAX_VALUE;
            for (ItemEntity item : server.getEntitiesOfClass(ItemEntity.class,
                    getBoundingBox().inflate(SEARCH_RADIUS, 2.0D, SEARCH_RADIUS),
                    e -> e.isAlive() && MaggotForaging.isEdibleMeat(e.getItem()))) {
                double dist = distanceToSqr(item.getX(), item.getY(), item.getZ());
                if (dist < bestDist) {
                    bestDist = dist;
                    best = item;
                }
            }
            return best;
        }

        private boolean closeTo(ItemEntity item) {
            return item != null && distanceToSqr(item.getX(), item.getY(), item.getZ()) <= EAT_DISTANCE_SQR;
        }

        @Override public boolean canUse() {
            // «Насытившаяся» личинка (FED_COUNT >= 2) не обязана сидеть голодная:
            // пока сайт для окукливания не найден, мясо — её основной корм
            // (заказчик 2026-11-30: «личинка не ест мясо»).
            if (!(level() instanceof ServerLevel server) || pendingTarget != null || !mayWork()
                    || tickCount < meatSearchCooldown) return false;
            meatSearchCooldown = tickCount + 20;
            target = findNearestMeat(server);
            return target != null;
        }

        @Override public boolean canContinueToUse() {
            return valid(target) && distanceToSqr(target.getX(), target.getY(), target.getZ()) < 256.0D
                    && mayWork() && (fedTicks > 0 || elapsed < 200);
        }

        @Override public void start() {
            elapsed = 0;
            fedTicks = 0;
            if (target == null || !level().isLoaded(target.blockPosition()) || !valid(target)) {
                stop();
                return;
            }
            if (closeTo(target)) {
                getNavigation().stop();
            } else {
                getNavigation().moveTo(target.getX() + 0.5D, target.getY(), target.getZ() + 0.5D, 0.8D);
            }
        }

        @Override public boolean requiresUpdateEveryTick() { return true; }

        @Override public void tick() {
            if (!(level() instanceof ServerLevel server) || !valid(target) || !level().isLoaded(target.blockPosition())) {
                stop();
                return;
            }
            // Capture before the mobGriefing hook: it may replace the item or feeder.
            boolean due = fedTicks + 1 >= EAT_TICKS && closeTo(target);
            var meal = due ? com.carnis.mod.world.MaggotItemMeal.capture(server, BiomassMaggotEntity.this, target) : null;
            if ((due && meal == null) || !mayWork() || !valid(target) || !level().isLoaded(target.blockPosition())) {
                stop();
                return;
            }
            elapsed++;
            getLookControl().setLookAt(target, 30.0F, 30.0F);
            if (closeTo(target)) {
                getNavigation().stop();
                entityData.set(ACTION, 1);
                fedTicks++;
                if (fedTicks % 20 == 0) playSound(SoundEvents.GENERIC_EAT, 0.8F, 1.1F);
                if (fedTicks >= EAT_TICKS) {
                    if (meal != null && com.carnis.mod.world.MaggotItemMeal.consume(meal))
                        playSound(SoundEvents.GENERIC_EAT, 0.8F, 1.0F);
                    stop();
                }
            } else if (elapsed % 10 == 0) {
                getNavigation().moveTo(target.getX() + 0.5D, target.getY(), target.getZ() + 0.5D, 0.8D);
            }
        }

        @Override public void stop() {
            target = null;
            fedTicks = 0;
            getNavigation().stop();
            entityData.set(ACTION, 0);
        }
    }

    private final class BurrowGoal extends SearchGoal {
        BurrowGoal() { super(WorkType.BURROW); }
    }

    /** Work continues while stationary; the search goal never pretends navigation is active. */
    private final class WorkGoal extends Goal {
        private BlockPos target;
        private WorkType type;
        private int workTicks;

        WorkGoal() { setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK)); }

        @Override public boolean canUse() {
            if (pendingTarget == null || pendingType == null) {
                clearPendingWork();
                return false;
            }
            if (!mayWork() || !level().isLoaded(pendingTarget) || !validTarget(pendingType, pendingTarget)
                    || !closeTo(pendingTarget)) {
                clearPendingWork();
                return false;
            }
            return true;
        }

        @Override public void start() {
            target = pendingTarget;
            type = pendingType;
            clearPendingWork();
            workTicks = 0;
            getNavigation().stop();
        }

        @Override public boolean canContinueToUse() {
            return target != null && type != null && level().isLoaded(target) && validTarget(type, target)
                    && closeTo(target) && mayWork();
        }

        @Override public boolean requiresUpdateEveryTick() { return true; }

        @Override public void stop() {
            target = null;
            type = null;
            workTicks = 0;
            getNavigation().stop();
            entityData.set(ACTION, 0);
        }

        @Override public void tick() {
            if (target == null || type == null || !(level() instanceof ServerLevel server)
                    || !server.isLoaded(target) || !validTarget(type, target) || !closeTo(target) || !mayWork()) {
                stop();
                return;
            }
            // The mob-griefing hook may have moved the worker or changed its target.
            if (target == null || type == null || !validTarget(type, target) || !closeTo(target)) {
                stop(); return;
            }
            workTicks++;
            if (type == WorkType.EAT) {
                entityData.set(ACTION, 1);
                if (workTicks % 20 == 0) playSound(SoundEvents.GENERIC_EAT, 0.8F, 1.0F);
                if (workTicks >= 70) {
                    boolean consumed = com.carnis.mod.world.HiveRemainsSettlement.consume(server, BiomassMaggotEntity.this, target);
                    if (consumed) {
                        getPersistentData().putInt(FED_COUNT, getPersistentData().getInt(FED_COUNT) + 1);
                        server.playSound(null, target, SoundEvents.GENERIC_EAT, SoundSource.HOSTILE, 1.0F, 1.0F);
                    }
                    stop();
                }
            } else {
                entityData.set(ACTION, 2);
                if (workTicks % 5 == 0) {
                    server.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, server.getBlockState(target.below())),
                            getX(), getY() + 0.1D, getZ(), 8, 0.15D, 0.05D, 0.15D, 0.03D);
                    server.sendParticles(ModParticles.BIOMASS_SPARK.get(), getX(), getY() + 0.1D, getZ(),
                            3, 0.1D, 0.05D, 0.1D, 0.02D);
                }
                if (workTicks >= 50) {
                    BlockState bulb = ModBlocks.FLESH_BULB.get().defaultBlockState().setValue(FleshBulbBlock.HANGING, false);
                    var id = com.carnis.mod.economy.HiveNodeIdentity.readEntity(getPersistentData(), getUUID());
                    if (!id.isValid()) {
                        CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_burrow_rejected member={} site={} reason=invalid_identity", getUUID(), target);
                        stop(); return;
                    }
                    BlockPos site = target.immutable();
                    boolean built;
                    if (id.isBound()) {
                        built = com.carnis.mod.economy.BulbConstructionEconomy.build(server, site, BiomassMaggotEntity.this, bulb,
                                () -> site.equals(target) && validTarget(WorkType.BURROW, site) && closeTo(site));
                    } else {
                        built = com.carnis.mod.economy.LegacyMemberFence.allowed(server, BiomassMaggotEntity.this)
                            && com.carnis.mod.economy.DestructionFence.allowed(server, target)
                            && com.carnis.mod.economy.DestructionFence.allowed(server, target.below())
                            && validTarget(WorkType.BURROW, target) && closeTo(target)
                            && server.isEmptyBlock(target) && server.getBlockEntity(target) == null
                            && server.setBlockAndUpdate(target, bulb);
                    }
                    if (built) discard();
                    else {
                        rejectedBurrowSite = site;
                        rejectedBurrowUntil = tickCount + 200;
                        CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_burrow_rejected member={} site={} reason=build_failed retry_after_ticks=200", getUUID(), site);
                    }
                    stop();
                }
            }
        }
    }
}
