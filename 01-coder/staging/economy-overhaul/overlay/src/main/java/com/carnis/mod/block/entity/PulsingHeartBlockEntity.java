package com.carnis.mod.block.entity;

import com.carnis.mod.entity.CerebralNexusEntity;
import com.carnis.mod.entity.HiveSentinelEntity;
import com.carnis.mod.init.ModBlockEntities;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.init.ModEntities;
import com.carnis.mod.init.ModParticles;
import com.carnis.mod.init.ModSounds;
import com.carnis.mod.event.ProgressionEvents;
import com.carnis.mod.world.HiveNetwork;
import com.carnis.mod.world.infection.InfectionTickQueue;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import software.bernie.geckolib.animatable.GeoBlockEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;

public final class PulsingHeartBlockEntity extends BlockEntity implements GeoBlockEntity {
    public static final int PULSE_INTERVAL_TICKS = 100;
    public static final int PULSE_RADIUS = 8;
    private static final RawAnimation PULSE_ANIMATION = RawAnimation.begin().thenLoop("animation.biome_heart.idle");
    /** Минимальная чебышёвская дистанция между органами Улья (7x7x7 блоков). */
    private final AnimatableInstanceCache animationCache = GeckoLibUtil.createInstanceCache(this);
    private final Set<Long> infected = new HashSet<>();
    private final List<Long> generatedTissue = new ArrayList<>();
    private long biomass;
    private long nextBroodSpawn;
    private UUID sentinel;
    private UUID commandingNexus;
    // Economic identity is separate from the older proximity-based command owner.
    private com.carnis.mod.economy.HiveNodeIdentity economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.unboundBlock();
    // Pending manual registration survives a normal chunk reload; it is not a legacy heart.
    private UUID manualPlacementSource;
    private boolean invalidManualPlacement;
    public boolean manualPlacementPending() { return manualPlacementSource != null || invalidManualPlacement; }
    public void beginManualPlacement() {
        if (manualPlacementPending() || !economicIdentityValid() || economicHiveId() != null) return;
        manualPlacementSource = UUID.randomUUID(); setChanged();
    }
    private boolean initialized;
    private int growthBoostCursor;
    // Transient: retry a different first satellite if the initial anchor has no partner.
    private int promotionSatelliteCursor;
    private long lastGrowthBoostLog;
    private long nextPromotionBlockedLog;
    private long nextOrganWaitingLog;
    private long savingsEvaluatedTick = Long.MIN_VALUE;
    private int savingsOrgan = -1;
    private BlockPos savingsSite;
    private HiveSentinelEntity savingsCollisionProbe;
    // Failed entity insertions may be caused by another mod even when geometry is clear.
    private final com.carnis.mod.economy.OrganSiteBackoff sentinelSiteBackoff = new com.carnis.mod.economy.OrganSiteBackoff();

    public PulsingHeartBlockEntity(BlockPos pos, BlockState state) { super(ModBlockEntities.PULSING_HEART.get(), pos, state); }
    public int getInfectedBlocksCount() { return infected.size(); }
    public boolean adoptUnboundSentinel(HiveSentinelEntity guard) {
        if (!(level instanceof ServerLevel server) || isRemoved() || guard.level() != server
                || !guard.isAlive() || guard.isRemoved() || guard.getHeartPos() != null
                || !server.hasChunkAt(worldPosition) || guard.blockPosition().distSqr(worldPosition) > 32D * 32D
                || sentinel != null && !sentinel.equals(guard.getUUID())) return false;
        sentinel = guard.getUUID(); guard.setHeartPos(worldPosition); setChanged(); return true;
    }
    public UUID economicHiveId() { return economicIdentity.hive(); }
    public UUID economicInstanceId() { return economicIdentity.instance(); }
    public boolean economicIdentityValid() { return economicIdentity.isValid(); }
    public boolean bindEconomicIdentity(UUID hive, UUID instance) {
        if (!economicIdentity.bind(hive, instance)) return false;
        setChanged(); return true;
    }
    public UUID savedCommandingNexus() { return commandingNexus; }
    public void setCommandingNexus(UUID id) {
        commandingNexus = id; setChanged();
        if (level instanceof ServerLevel server && id != null)
            com.carnis.mod.world.OrganRecoveryCooldown.bind(server, worldPosition, id);
    }
    public CerebralNexusEntity controllingNexus(ServerLevel server) {
        CerebralNexusEntity nexus = com.carnis.mod.world.HiveCommand.resolveNexus(server, worldPosition, commandingNexus);
        UUID next = nexus == null ? null : nexus.getUUID();
        if (!java.util.Objects.equals(next, commandingNexus)) {
            commandingNexus = next; setChanged();
            if (next != null) com.carnis.mod.world.OrganRecoveryCooldown.bind(server, worldPosition, next);
        }
        return nexus;
    }
    public void seedGeneratedTissue(List<BlockPos> positions) {
        for (BlockPos pos : positions) generatedTissue.add(pos.asLong());
        setChanged();
    }
    public long getBiomass() {
        if (!economicIdentityValid()) return 0; // corrupt identity must not become a legacy account
        if (manualPlacementPending()) return 0;
        if (economicHiveId() != null && level instanceof ServerLevel server)
            return com.carnis.mod.economy.HiveHeartExperiment.balance(server, this);
        return biomass;
    }
    public void addBiomass(long value) {
        if (value <= 0 || !economicIdentityValid() || manualPlacementPending()) return;
        if (economicHiveId() != null) {
            if (level instanceof ServerLevel server)
                com.carnis.mod.economy.HiveHeartExperiment.credit(server, this, value, "heart_other");
            return;
        }
        biomass = biomass > Long.MAX_VALUE - value ? Long.MAX_VALUE : biomass + value;
        setChanged();
    }
    public void observeInfection(BlockPos pos, boolean present) {
        if (pos.distSqr(worldPosition) > 32D * 32D) return;
        if (present ? infected.add(pos.asLong()) : infected.remove(pos.asLong())) setChanged();
    }
    public void sentinelDied(UUID id) {
        if (id.equals(sentinel)) {
            if (level instanceof ServerLevel server) HiveNetwork.get(server).consumeSentinelDeath(id);
            sentinel = null; setChanged();
        }
    }
    @Override protected void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag);
        tag.putLongArray("InfectedPositions", new ArrayList<>(infected));
        tag.putLongArray("GeneratedTissuePending", generatedTissue);
        tag.putInt("infected_blocks_count", infected.size());
        tag.putLong("ClusterBiomass", biomass);
        tag.putLong("NextBroodSpawn", nextBroodSpawn);
        if (sentinel != null) tag.putUUID("Sentinel", sentinel);
        if (commandingNexus != null) tag.putUUID("CommandingNexus", commandingNexus);
        economicIdentity.write(tag);
        if (manualPlacementSource != null) tag.putUUID("CarnisManualPlacement", manualPlacementSource);
        else if (invalidManualPlacement) tag.putString("CarnisManualPlacement", "invalid");
    }
    @Override public void load(CompoundTag tag) {
        super.load(tag); infected.clear();
        for (long p : tag.getLongArray("InfectedPositions")) infected.add(p);
        generatedTissue.clear();
        for (long p : tag.getLongArray("GeneratedTissuePending")) generatedTissue.add(p);
        biomass = Math.max(0, tag.getLong("ClusterBiomass"));
        nextBroodSpawn = Math.max(0L, tag.getLong("NextBroodSpawn"));
        sentinel = tag.hasUUID("Sentinel") ? tag.getUUID("Sentinel") : null;
        commandingNexus = tag.hasUUID("CommandingNexus") ? tag.getUUID("CommandingNexus") : null;
        economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.readBlock(tag);
        manualPlacementSource = tag.hasUUID("CarnisManualPlacement") ? tag.getUUID("CarnisManualPlacement") : null;
        invalidManualPlacement = tag.contains("CarnisManualPlacement") && manualPlacementSource == null;
        initialized = false;
    }
    public static void serverTick(Level world, BlockPos pos, BlockState state, PulsingHeartBlockEntity heart) {
        if (!(world instanceof ServerLevel level)) return;
        if (heart.manualPlacementPending()) {
            if (heart.manualPlacementSource != null && level.getGameTime() % 100 == Math.floorMod(pos.asLong(), 100)) {
                if (com.carnis.mod.economy.ManualHiveBootstrap.heart(level, heart, heart.manualPlacementSource)) {
                    if (com.carnis.mod.economy.ManualHiveBootstrap.claimStar(level, heart))
                        com.carnis.mod.world.infection.HeartBirthInfection.apply(level, heart);
                    heart.manualPlacementSource = null; heart.setChanged();
                }
            }
            // Never run free legacy pulse actions while ownership is unresolved.
            return;
        }
        if (!heart.initialized) {
            // Rebuild from the event-maintained index, never from a cube of world blocks.
            heart.infected.clear();
            for (BlockPos p : HiveNetwork.get(level).positions(HiveNetwork.Kind.INFECTION, pos, 32)) heart.infected.add(p.asLong());
            heart.initialized = true;
            heart.setChanged();
        }
        if (!heart.generatedTissue.isEmpty()) {
            int count = Math.min(64, heart.generatedTissue.size());
            List<BlockPos> batch = new ArrayList<>(count);
            for (int i = 0; i < count; i++) batch.add(BlockPos.of(heart.generatedTissue.get(i)));
            HiveNetwork.registerGenerated(level, pos, batch);
            heart.generatedTissue.subList(0, count).clear();
            heart.setChanged();
        }
        if (!InfectionTickQueue.refreshHeartChunk(level, pos)) return;
        if (Math.floorMod(level.getGameTime() + Math.floorMod(pos.asLong(), PULSE_INTERVAL_TICKS), PULSE_INTERVAL_TICKS) == 0)
            heart.pulse(level);
    }
    private void pulse(ServerLevel level) {
        if (!economicIdentityValid()) return; // never run free legacy actions on malformed ownership
        com.carnis.mod.event.AmalgamationHandler.onHighBiomassPulse(level, worldPosition);
        maybeSpawnBroodLarva(level);
        if (sentinel != null && HiveNetwork.get(level).consumeSentinelDeath(sentinel)) { sentinel = null; setChanged(); }
        // Repair old saves where another heart had overwritten the guard's owner.
        // A missing entity may just be unloaded: never clear its UUID on that basis.
        if (sentinel != null && level.getEntity(sentinel) instanceof HiveSentinelEntity assigned) {
            if (assigned.getHeartPos() == null) assigned.setHeartPos(worldPosition);
            else if (!worldPosition.equals(assigned.getHeartPos())) { sentinel = null; setChanged(); }
        }
        if (sentinel == null) {
            var area = new net.minecraft.world.phys.AABB(worldPosition).inflate(32);
            for (HiveSentinelEntity guard : level.getEntitiesOfClass(HiveSentinelEntity.class, area,
                    e -> e.isAlive() && e.blockPosition().distSqr(worldPosition) <= 1024
                            && worldPosition.equals(e.getHeartPos()))) {
                sentinel = guard.getUUID(); guard.setHeartPos(worldPosition); setChanged(); break;
            }
        }
        int queued = 0;
        // 2026-11-29: кандидаты берём из индекса Улья в радиусе пульса, а не
        // перебором всего когда-либо наблюдаемого сердца. Порядок по дистанции сохраняем.
        java.util.List<BlockPos> nearFlesh = new ArrayList<>();
        for (BlockPos p : HiveNetwork.get(level).positions(HiveNetwork.Kind.INFECTION, worldPosition, PULSE_RADIUS)) {
            if (!level.hasChunkAt(p)) continue;
            if (InfectionTickQueue.isInfectionSource(level.getBlockState(p))) nearFlesh.add(p);
        }
        nearFlesh.sort(java.util.Comparator.comparingDouble(p -> p.distSqr(worldPosition)));
        for (BlockPos p : nearFlesh) {
            InfectionTickQueue.enqueueHeartPulse(level, p);
            if (++queued >= 6) break;
        }
        if (!level.getGameRules().getBoolean(net.minecraft.world.level.GameRules.RULE_MOBGRIEFING)) return;
        prioritizeOrganDevelopment(level);
        boostPaidGrowth(level);
    }

    /** Also called immediately after a confirmed offering, before random growth spends it. */
    public void prioritizeOrganDevelopment(ServerLevel level) {
        if (level == null || isRemoved() || this.level != level || !level.hasChunkAt(worldPosition)
                || level.getBlockEntity(worldPosition) != this || manualPlacementPending() || !economicIdentityValid()
                || !level.getGameRules().getBoolean(net.minecraft.world.level.GameRules.RULE_MOBGRIEFING)) return;
        int next = nextNeededOrgan(level);
        if (next >= 0) { morphBlock(level, next); return; }
        if (infected.size() >= 100 && sentinel != null && getBiomass() >= 200
                && HiveNetwork.nearestLoadedAny(level, worldPosition, 32,
                        HiveNetwork.Kind.EYE, HiveNetwork.Kind.ALL_SEEING_EYE) != null
                && HiveNetwork.nearestLoadedAny(level, worldPosition, 32,
                        HiveNetwork.Kind.POOL, HiveNetwork.Kind.MAW) != null
                && HiveNetwork.nearestLoadedAny(level, worldPosition, 32,
                        HiveNetwork.Kind.PILLAR, HiveNetwork.Kind.DOME) != null) metamorphose(level);
    }

    /** One highest-priority currently eligible organ; the same order is used by spending and spawning. */
    private int nextNeededOrgan(ServerLevel level) {
        if (infected.size() >= 25 && !hasOrgan(level, HiveNetwork.Kind.EYE, HiveNetwork.Kind.ALL_SEEING_EYE)
                && organReady(level, com.carnis.mod.world.OrganRecoveryCooldown.Kind.EYE)) return 0;
        if (infected.size() >= 50 && sentinel == null && organReady(level, com.carnis.mod.world.OrganRecoveryCooldown.Kind.SENTINEL)) return 1;
        if (infected.size() >= 75 && !hasOrgan(level, HiveNetwork.Kind.POOL, HiveNetwork.Kind.MAW)
                && organReady(level, com.carnis.mod.world.OrganRecoveryCooldown.Kind.POOL)) return 2;
        if (infected.size() >= 100 && !hasOrgan(level, HiveNetwork.Kind.PILLAR, HiveNetwork.Kind.DOME)
                && organReady(level, com.carnis.mod.world.OrganRecoveryCooldown.Kind.PILLAR)) return 3;
        return -1;
    }
    /** Conditional growth floor. A cached site is rechecked; missing sites are rescanned at most 20 ticks later. */
    public long organGrowthSavings(ServerLevel level, com.carnis.mod.economy.HiveEconomyData data) {
        if (level == null || level != this.level || manualPlacementPending() || economicHiveId() == null
                || data == null || data.isWriteFailed() || data.hasPendingPromotion(economicHiveId())
                || !level.getGameRules().getBoolean(net.minecraft.world.level.GameRules.RULE_MOBGRIEFING)) return 0;
        int organ = nextNeededOrgan(level);
        if (organ < 0 || pendingOrgan(data, organ)) return 0;
        long now = level.getGameTime();
        if (savingsEvaluatedTick == Long.MIN_VALUE || now < savingsEvaluatedTick || now - savingsEvaluatedTick >= 20
                || savingsOrgan != organ
                || savingsSite != null && !eligibleOrganSite(level, savingsSite, organ, organPositions(level))) {
            savingsSite = pickFlesh(level, organ); savingsOrgan = organ; savingsEvaluatedTick = level.getGameTime();
        }
        if (savingsSite == null) return 0;
        return switch (organ) {
            case 0 -> com.carnis.mod.economy.HiveSpendJournal.Action.HEART_EYE_SUPPORTED.price();
            // Sentinel is an emergency spend and may use the ordinary reserve.
            case 1 -> Math.max(0L, com.carnis.mod.economy.HiveSpendJournal.Action.SENTINEL.price() - data.reserve(economicHiveId()));
            case 2 -> com.carnis.mod.economy.HiveSpendJournal.Action.HEART_POOL_SUPPORTED.price();
            default -> com.carnis.mod.economy.HiveSpendJournal.Action.HEART_PILLAR_SUPPORTED.price();
        };
    }
    private boolean pendingOrgan(com.carnis.mod.economy.HiveEconomyData data, int organ) {
        var current = switch (organ) {
            case 0 -> com.carnis.mod.economy.HiveSpendJournal.Action.HEART_EYE_SUPPORTED;
            case 1 -> com.carnis.mod.economy.HiveSpendJournal.Action.SENTINEL;
            case 2 -> com.carnis.mod.economy.HiveSpendJournal.Action.HEART_POOL_SUPPORTED;
            default -> com.carnis.mod.economy.HiveSpendJournal.Action.HEART_PILLAR_SUPPORTED;
        };
        var legacy = switch (organ) {
            case 0 -> com.carnis.mod.economy.HiveSpendJournal.Action.HEART_EYE;
            case 2 -> com.carnis.mod.economy.HiveSpendJournal.Action.HEART_POOL;
            case 3 -> com.carnis.mod.economy.HiveSpendJournal.Action.HEART_PILLAR;
            default -> current;
        };
        return data.hasPendingSpend(economicHiveId(), current) || data.hasPendingSpend(economicHiveId(), legacy);
    }

    /** Nearest-source preference plus a bounded rotating suffix. Mutations revalidate ownership. */
    private void boostPaidGrowth(ServerLevel level) {
        UUID hive = economicHiveId();
        if (hive == null) return;
        var data = com.carnis.mod.economy.HiveHeartExperiment.checked(level, this);
        if (data == null) return;
        var candidates = new ArrayList<BlockPos>();
        var indexedSources = new java.util.HashSet<BlockPos>(HiveNetwork.get(level).positions(HiveNetwork.Kind.INFECTION, worldPosition,
                com.carnis.mod.economy.GrowthBoostPolicy.RADIUS));
        indexedSources.addAll(HiveNetwork.get(level).positions(HiveNetwork.Kind.VEIN_SOIL_ANCHOR, worldPosition,
                com.carnis.mod.economy.GrowthBoostPolicy.RADIUS));
        for (BlockPos p : indexedSources) {
            if (!level.hasChunkAt(p)) continue;
            BlockState state = level.getBlockState(p);
            if (state.is(ModBlocks.LIVING_FLESH.get()) || state.is(ModBlocks.FLESH_VEINS.get())
                    || state.is(ModBlocks.VEINED_SOIL.get())) candidates.add(p);
        }
        candidates.sort(java.util.Comparator.comparingDouble((BlockPos p) -> p.distSqr(worldPosition))
                .thenComparingLong(BlockPos::asLong));
        int size = candidates.size(), processed = 0, attempted = 0, feeding = 0;
        int budget = com.carnis.mod.economy.GrowthBoostPolicy.count(size);
        for (int i = 0; i < budget; i++) {
            if (data.isWriteFailed() || com.carnis.mod.economy.HiveHeartExperiment.checked(level, this) != data) break;
            BlockPos p = candidates.get(com.carnis.mod.economy.GrowthBoostPolicy.scheduledIndex(growthBoostCursor, i, size));
            processed++;
            if (!hive.equals(com.carnis.mod.economy.VeinGrowthEconomy.owner(level, p))) continue;
            if (level.getBlockState(p).is(ModBlocks.LIVING_FLESH.get())) {
                feeding++;
                com.carnis.mod.world.infection.FleshFeeding.feedFromFlesh(level, p, level.random);
            }
            if (data.isWriteFailed() || com.carnis.mod.economy.HiveHeartExperiment.checked(level, this) != data) break;
            if (!com.carnis.mod.economy.GrowthBoostPolicy.canAttempt(data.available(hive), data.reserve(hive))) continue;
            attempted++;
            com.carnis.mod.world.infection.VeinMutationEngine.boostPaidSource(level, p, hive, worldPosition);
        }
        growthBoostCursor = com.carnis.mod.economy.GrowthBoostPolicy.nextScheduledCursor(growthBoostCursor, processed, size);
        if (level.getGameTime() - lastGrowthBoostLog >= 400) {
            lastGrowthBoostLog = level.getGameTime();
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=growth_boost heart={} hive={} indexed={} scanned={} attempted={} feeding_attempted={} available={} reserve={} infected={} world_save_atomic=false",
                    worldPosition, hive, size, processed, attempted, feeding, data.available(hive), data.reserve(hive), infected.size());
        }
    }

    /** Nearby confirmed upgradeable organs only; the check is not an assurance of a viable job. */
    private boolean hasEconomicBroodWork(ServerLevel level) {
        UUID hive = economicHiveId();
        if (hive == null) return true;
        for (HiveNetwork.Kind kind : new HiveNetwork.Kind[]{HiveNetwork.Kind.EYE, HiveNetwork.Kind.ALL_SEEING_EYE,
                HiveNetwork.Kind.POOL, HiveNetwork.Kind.PILLAR, HiveNetwork.Kind.DOME}) {
            for (BlockPos p : HiveNetwork.get(level).positions(kind, worldPosition, 32)) {
                var b = switch (kind) {
                    case EYE, ALL_SEEING_EYE -> com.carnis.mod.economy.EyeEconomy.binding(level, p);
                    case POOL -> com.carnis.mod.economy.BasinEconomy.binding(level, p);
                    case PILLAR -> com.carnis.mod.economy.PillarEconomy.binding(level, p);
                    case DOME -> com.carnis.mod.economy.DomeEconomy.binding(level, p);
                    default -> null;
                };
                if (b != null && hive.equals(b.hive())) return true;
            }
        }
        return false;
    }
    /**
     * Рождение личинки-отпрыска (3.17.0): сердце отдаёт биомассу (конфиг
     * brood_larva_cost, 0 — отключено), если число живых отпрысков в радиусе
     * 48 блоков меньше лимита (brood_larva_cap), и тратит накопленное.
     * Отпрыск выращивается/апгрейдит органы улья.
     */
    private void maybeSpawnBroodLarva(ServerLevel level) {
        var costCfg = com.carnis.mod.config.CarnisConfig.SERVER.broodLarvaCost;
        if (costCfg == null || costCfg.get() <= 0L) return;
        long cost = costCfg.get();
        int cap = com.carnis.mod.config.CarnisConfig.SERVER.broodLarvaCap.get();
        if (cap <= 0) return;
        if (economicHiveId() == null && biomass < cost) return;
        if (economicHiveId() != null && !hasEconomicBroodWork(level)) return;
        long now = level.getGameTime();
        if (now < nextBroodSpawn) return;
        net.minecraft.world.phys.AABB area = new net.minecraft.world.phys.AABB(worldPosition).inflate(48.0D);
        int larvae = level.getEntitiesOfClass(com.carnis.mod.entity.BroodLarvaEntity.class, area,
                e -> e.isAlive() && e.spawnOriginDistanceSquared(worldPosition) <= 48.0D * 48.0D).size();
        if (larvae >= cap) return;
        BlockPos spawnPos = null;
        for (BlockPos candidate : net.minecraft.core.BlockPos.betweenClosed(worldPosition.above(), worldPosition.above(2))) {
            if (level.isEmptyBlock(candidate)) { spawnPos = candidate.immutable(); break; }
        }
        if (spawnPos == null) return;
        var larva = com.carnis.mod.init.ModEntities.BROOD_LARVA.get().create(level);
        if (larva == null) return;
        larva.moveTo(spawnPos.getX() + 0.5D, spawnPos.getY(), spawnPos.getZ() + 0.5D,
                level.random.nextFloat() * 360.0F, 0.0F);
        larva.setPersistenceRequired();
        larva.setSpawnOrigin(worldPosition);
        if (economicHiveId() != null) {
            var outcome = com.carnis.mod.economy.HeartBirthEconomy.spawn(level, this, spawnPos, larva,
                    com.carnis.mod.economy.HiveSpendJournal.Action.HEART_LARVA, cost,
                    () -> level.addFreshEntity(larva) ? com.carnis.mod.economy.HeartBirthEconomy.Outcome.SPAWNED
                            : com.carnis.mod.economy.HeartBirthEconomy.Outcome.REJECTED);
            if (outcome != com.carnis.mod.economy.HeartBirthEconomy.Outcome.SPAWNED) return;
        } else {
            if (!level.addFreshEntity(larva)) return;
            biomass -= cost; // unbound legacy heart
        }
        nextBroodSpawn = now + 600;
        setChanged();
        level.playSound(null, worldPosition, ModSounds.PULSING_HEART_BEAT.get(), SoundSource.BLOCKS, 1.0F, 1.25F);
        level.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                spawnPos.getX() + 0.5D, spawnPos.getY() + 0.3D, spawnPos.getZ() + 0.5D,
                18, 0.25D, 0.2D, 0.25D, 0.04D);
    }

    private boolean hasOrgan(ServerLevel level, HiveNetwork.Kind kind) {
        return hasOrgan(level, new HiveNetwork.Kind[]{kind});
    }
    private boolean hasOrgan(ServerLevel level, HiveNetwork.Kind... kinds) {
        for (HiveNetwork.Kind kind : kinds) {
            for (BlockPos p : HiveNetwork.get(level).positions(kind, worldPosition, 32)) {
                if (!level.hasChunkAt(p)) return true; // Unknown unloaded organ is not duplicated.
                BlockState state = level.getBlockState(p);
                if (kind == HiveNetwork.Kind.EYE && state.is(ModBlocks.HIVE_EYE.get())) return true;
                if (kind == HiveNetwork.Kind.ALL_SEEING_EYE && state.is(ModBlocks.ALL_SEEING_EYE.get())) return true;
                if (kind == HiveNetwork.Kind.POOL && state.is(ModBlocks.STOMACH_POOL.get())) return true;
                if (kind == HiveNetwork.Kind.MAW && state.is(ModBlocks.ABYSSAL_MAW.get())) return true;
                if (kind == HiveNetwork.Kind.PILLAR && state.is(ModBlocks.NERVE_PILLAR.get())) return true;
                if (kind == HiveNetwork.Kind.DOME && state.is(ModBlocks.NERVE_DOME_CORE.get())) return true;
            }
        }
        return false;
    }
    /**
     * Позиции структур, между которыми Сердце обязано держать дистанцию:
     * органы (из индекса — глаз/пасть/столп и их апгрейды) и стражи (сущности).
     * 2026-11-29: органы больше не встают «в упор» друг к другу.
     */
    private java.util.List<BlockPos> organPositions(ServerLevel level) {
        java.util.List<BlockPos> organs = new java.util.ArrayList<>();
        var index = com.carnis.mod.world.HiveNetwork.get(level);
        for (com.carnis.mod.world.HiveNetwork.Kind kind : new com.carnis.mod.world.HiveNetwork.Kind[]{
                com.carnis.mod.world.HiveNetwork.Kind.EYE,
                com.carnis.mod.world.HiveNetwork.Kind.ALL_SEEING_EYE,
                com.carnis.mod.world.HiveNetwork.Kind.POOL,
                com.carnis.mod.world.HiveNetwork.Kind.MAW,
                com.carnis.mod.world.HiveNetwork.Kind.PILLAR,
                com.carnis.mod.world.HiveNetwork.Kind.DOME,
                com.carnis.mod.world.HiveNetwork.Kind.SPIRE,
                com.carnis.mod.world.HiveNetwork.Kind.WHIP }) {
            organs.addAll(index.positions(kind, worldPosition, 64));
        }
        net.minecraft.world.phys.AABB guards = new net.minecraft.world.phys.AABB(worldPosition).inflate(64.0D);
        for (HiveSentinelEntity guard : level.getEntitiesOfClass(HiveSentinelEntity.class, guards,
                e -> e.isAlive() && e.blockPosition().distSqr(worldPosition) <= 64.0D * 64.0D)) {
            organs.add(guard.blockPosition());
        }
        return organs;
    }

    /** Чебышёвская дистанция между органами; порог — config organ_min_spacing (по умолчанию 7). */
    private static boolean organsWithin(BlockPos candidate, java.util.List<BlockPos> organs) {
        int spacing = com.carnis.mod.config.CarnisConfig.SERVER.organMinSpacing.get();
        if (spacing <= 0) return false; // ограничение отключено
        for (BlockPos organ : organs) {
            int dx = Math.abs(organ.getX() - candidate.getX());
            int dy = Math.abs(organ.getY() - candidate.getY());
            int dz = Math.abs(organ.getZ() - candidate.getZ());
            if (Math.max(dx, Math.max(dy, dz)) < spacing) return true;
        }
        return false;
    }

    private boolean eligibleOrganSite(ServerLevel level, BlockPos p, int organ, java.util.List<BlockPos> organs) {
        double d=p.distSqr(worldPosition); BlockPos above=p.above();
        if (d < 64 || d > 576 || !level.hasChunkAt(p) || !level.hasChunkAt(p.below()) || !level.hasChunkAt(above)
                || level.isOutsideBuildHeight(above) || !level.getBlockState(p).is(ModBlocks.LIVING_FLESH.get())
                || !level.isEmptyBlock(above) || level.getBlockEntity(above)!=null
                || !level.getBlockState(p.below()).isFaceSturdy(level,p.below(),Direction.UP) || organsWithin(p,organs)) return false;
        if (economicHiveId() != null) {
            if (com.carnis.mod.economy.FleshSupportEconomy.capture(level,p,economicHiveId(),null)==null
                    || !com.carnis.mod.economy.DestructionFence.allowed(level,above)) return false;
        } else if (!com.carnis.mod.economy.LegacyHeartSiteFence.allowed(level,p)) return false;
        if (organ == 1) {
            if (sentinelSiteBackoff.blocked(above.asLong(), level.getGameTime())) return false;
            if (savingsCollisionProbe == null) savingsCollisionProbe = ModEntities.HIVE_SENTINEL.get().create(level);
            if (savingsCollisionProbe == null) return false;
            savingsCollisionProbe.moveTo(above.getX()+.5,above.getY(),above.getZ()+.5,0,0);
            if (!level.noCollision(savingsCollisionProbe)) return false;
        }
        return true;
    }
    private BlockPos pickFlesh(ServerLevel level, int organ) {
        BlockPos selected=null; int seen=0;
        java.util.List<BlockPos> organs=organPositions(level);
        for (BlockPos p : HiveNetwork.get(level).positions(HiveNetwork.Kind.INFECTION, worldPosition, 24)) {
            if (eligibleOrganSite(level,p,organ,organs) && level.random.nextInt(++seen)==0) selected=p;
        }
        return selected;
    }
    private boolean organReady(ServerLevel level, com.carnis.mod.world.OrganRecoveryCooldown.Kind kind) {
        return com.carnis.mod.world.OrganRecoveryCooldown.ready(level, worldPosition, kind);
    }
    private void organWaiting(ServerLevel level, Object kind, String reason) {
        if (level.getGameTime() < nextOrganWaitingLog) return;
        nextOrganWaitingLog = level.getGameTime() + 400;
        com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_organ_wait heart={} hive={} kind={} reason={} infected={} balance={}",
                worldPosition, economicHiveId(), kind, reason, infected.size(), getBiomass());
    }
    private void morphBlock(ServerLevel level, int organ) {
        var kind = switch (organ) {
            case 0 -> com.carnis.mod.world.OrganRecoveryCooldown.Kind.EYE;
            case 1 -> com.carnis.mod.world.OrganRecoveryCooldown.Kind.SENTINEL;
            case 2 -> com.carnis.mod.world.OrganRecoveryCooldown.Kind.POOL;
            case 3 -> com.carnis.mod.world.OrganRecoveryCooldown.Kind.PILLAR;
            default -> throw new IllegalArgumentException("Unknown organ " + organ);
        };
        if (!organReady(level, kind)) return;
        BlockPos pos = pickFlesh(level, organ);
        if (pos == null) { organWaiting(level, kind, "no_eligible_flesh_site"); return; }
        if (economicHiveId() != null && (organ == 0 || organ == 2 || organ == 3)) {
            BlockPos target = pos.above();
            var organKind = organ == 0 ? com.carnis.mod.economy.HeartOrganEconomy.Kind.EYE
                    : organ == 2 ? com.carnis.mod.economy.HeartOrganEconomy.Kind.POOL
                    : com.carnis.mod.economy.HeartOrganEconomy.Kind.PILLAR;
            var ticket = com.carnis.mod.economy.HeartOrganEconomy.begin(level, this, target, organKind);
            if (ticket == null) { organWaiting(level, kind, "economic_preflight"); return; }
            var changes = new com.carnis.mod.world.PromotionWorldChanges(level);
            boolean placed, rollback = false, placementAttempted = false;
            try {
                BlockState replacement = organ == 0 ? ModBlocks.HIVE_EYE.get().defaultBlockState()
                        : organ == 2 ? ModBlocks.STOMACH_POOL.get().defaultBlockState()
                        : ModBlocks.NERVE_PILLAR.get().defaultBlockState();
                if (!changes.capture(target) || !com.carnis.mod.economy.HeartOrganEconomy.start(level, this, target, ticket)) {
                    placed = false; rollback = true; // no world action was attempted
                } else {
                    placementAttempted = true;
                    placed = changes.set(target, replacement)
                            && com.carnis.mod.economy.HeartOrganEconomy.bindPlaced(level, this, target, ticket);
                    if (!placed) rollback = changes.rollback();
                }
            } catch (RuntimeException failure) {
                com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_organ_exception kind={} pos={} tx={} reason={} held=true",
                        organKind, target, ticket.tx(), failure.toString());
                throw failure;
            }
            if (!com.carnis.mod.economy.HeartOrganEconomy.settle(level, target, ticket, placed, rollback, !placementAttempted) || !placed) return;
            level.playSound(null, pos, ModSounds.PULSING_HEART_BEAT.get(), SoundSource.BLOCKS, 1.0F, 1.0F);
            return;
        }
        if (economicHiveId() != null && organ == 1) {
            var guard = ModEntities.HIVE_SENTINEL.get().create(level);
            if (guard == null) return;
            BlockPos above = pos.above();
            guard.moveTo(above.getX() + .5, above.getY(), above.getZ() + .5, 0, 0);
            guard.setHeartPos(worldPosition); guard.setPersistenceRequired();
            // Do not delete the support to make room: block rollback cannot undo callbacks.
            if (!level.noCollision(guard)) { organWaiting(level, kind, "sentinel_collision"); return; }
            final boolean[] insertionRejected = { false };
            var outcome = com.carnis.mod.economy.HeartBirthEconomy.spawn(level, this, above, guard,
                    com.carnis.mod.economy.HiveSpendJournal.Action.SENTINEL,
                    com.carnis.mod.economy.HiveSpendJournal.Action.SENTINEL.price(),
                    () -> {
                        var result = com.carnis.mod.economy.HeartSentinelBirth.attempt(level, above, guard);
                        insertionRejected[0] = result == com.carnis.mod.economy.HeartBirthEconomy.Outcome.REJECTED;
                        return result;
                    });
            if (outcome != com.carnis.mod.economy.HeartBirthEconomy.Outcome.SPAWNED) {
                // Only a definitely rejected insertion is a site failure. Insufficient
                // funds or uncertain transactions must not suppress a valid site.
                if (outcome == com.carnis.mod.economy.HeartBirthEconomy.Outcome.REJECTED && insertionRejected[0]) {
                    sentinelSiteBackoff.rejected(above.asLong(), level.getGameTime());
                    savingsSite = null; savingsEvaluatedTick = Long.MIN_VALUE;
                    organWaiting(level, kind, "sentinel_site_rejected_retry_later");
                } else organWaiting(level, kind, "sentinel_spawn_or_economy");
                return;
            }
            sentinelSiteBackoff.clear();
            sentinel = guard.getUUID(); setChanged();
            level.playSound(null, pos, ModSounds.PULSING_HEART_BEAT.get(), SoundSource.BLOCKS, 1.0F, 1.0F);
            return;
        }
        // Unbound legacy heart only. Never use confirmed or uncertain economic tissue,
        // or place next to an active economic claim through this unjournaled path.
        if (economicHiveId() != null || !com.carnis.mod.economy.LegacyHeartSiteFence.allowed(level, pos)) return;
        boolean success = false;
        HiveSentinelEntity entity = null;
        if (organ == 1) {
            entity = ModEntities.HIVE_SENTINEL.get().create(level);
            if (entity != null) {
                BlockPos spawnPos = pos.above();
                entity.moveTo(spawnPos.getX() + .5, spawnPos.getY(), spawnPos.getZ() + .5, 0, 0);
                entity.setHeartPos(worldPosition); entity.setPersistenceRequired();
                // Legacy hearts must not delete possibly owned flesh either.
                success = com.carnis.mod.economy.LegacyHeartSiteFence.allowed(level, pos)
                        && com.carnis.mod.economy.HeartSentinelBirth.attempt(level, spawnPos, entity)
                        == com.carnis.mod.economy.HeartBirthEconomy.Outcome.SPAWNED;
            }
        } else {
            BlockState replacement = organ == 0 ? ModBlocks.HIVE_EYE.get().defaultBlockState()
                    : organ == 2 ? ModBlocks.STOMACH_POOL.get().defaultBlockState() : ModBlocks.NERVE_PILLAR.get().defaultBlockState();
            success = com.carnis.mod.economy.LegacyHeartSiteFence.allowed(level, pos)
                    && level.setBlockAndUpdate(pos.above(), replacement);
        }
        if (!success) return;
        if (organ == 1) { sentinel = entity.getUUID(); setChanged(); }
        level.playSound(null, pos, ModSounds.PULSING_HEART_BEAT.get(), SoundSource.BLOCKS, 1.0F, 1.0F);
    }
    /**
     * Metamorphosis 3.13.0 — безопасное рождение Мозгового Нексуса.
     *
     * Раньше нексус создавался на месте блока сердца до его удаления и при
     * плотном окружении из плоти: существо появлялось «замурованным»,
     * получало in_wall и задыхалось. Теперь:
     *  1. Проверка выполняется ДО любых изменений мира: ищется положение
     *     ног нексуса (AABB 1.3×2.2), не пересекающее несокрушимые блоки и
     *     блоки с хранилищами, в радиусе до ±2 по вертикали и ±2 по
     *     горизонтали; среди подходящих выбирается требующее минимум
     *     расчистки блоков.
     *  2. Спутники (два новых сердца), расчистка, снятие блока сердца и
     *     спавн выполняются как одна транзакция с полным откатом при сбое.
     *  3. Если безопасного положения нет — метаморфоза откладывается до
     *     следующего пульса (биомасса не тратится, мир не меняется).
     */
    private record SpawnSite(double x, double y, double z, List<BlockPos> clearBlocks, int dyRank) { }
    private static final double NEXUS_WIDTH = 1.3D;
    private static final double NEXUS_HEIGHT = 2.2D;

    private boolean isProtectedCell(BlockState state, Level level, BlockPos pos) {
        if (state.getDestroySpeed(level, pos) < 0.0F) return true; // несокрушимые (bedrock, barrier, …)
        if (state.hasBlockEntity()) return true;                    // сундуки, таблицы и т. п. — не трогаем
        if (state.getBlock() instanceof net.minecraft.world.level.block.BedBlock) return true;
        if (state.getBlock() instanceof net.minecraft.world.level.block.DoorBlock) return true;
        return false;
    }

    private boolean nexusSupported(ServerLevel level, double x, double y, double z, BlockPos oldHeart) {
        return com.carnis.mod.economy.NexusGroundPolicy.supported(x, y, z, NEXUS_WIDTH, (cx, cy, cz) -> {
            BlockPos support = new BlockPos(cx, cy, cz);
            return !support.equals(oldHeart) && !level.isOutsideBuildHeight(support) && level.hasChunkAt(support)
                    && level.getBlockState(support).isFaceSturdy(level, support, Direction.UP);
        });
    }

    private SpawnSite findNexusSpawn(ServerLevel level, BlockPos heart, List<BlockPos> reserved) {
        // Все клетки должны быть в загруженных чанках — никаких скрытых подгрузок.
        List<SpawnSite> sites = new ArrayList<>();
        // Сначала пробуем точное положение сердца (dy=0), затем смещения.
        // Порядок приоритета хранится и в самих площадках: сортировка ниже
        // обязана предпочитать МЕНЬШИЙ dy-tier, а не просто меньшую расчистку —
        // иначе площадка dy=+1 в воздухе (0 блоков на расчистку) всегда
        // побеждала площадку dy=0 (пара клеток плоти), и Нексус рождался
        // выше бывшего блока сердца, вися в пустоте (2026-11-29).
        int[] dyOrder = {0, 1, -1, 2, -2};
        for (int dyRank = 0; dyRank < dyOrder.length; dyRank++) {
            int dy = dyOrder[dyRank];
            for (int dx = -2; dx <= 2; dx++) {
                for (int dz = -2; dz <= 2; dz++) {
                    double x = heart.getX() + 0.5D + dx;
                    double z = heart.getZ() + 0.5D + dz;
                    double y = heart.getY() + dy;
                    double minX = x - NEXUS_WIDTH / 2.0D, maxX = x + NEXUS_WIDTH / 2.0D;
                    double minZ = z - NEXUS_WIDTH / 2.0D, maxZ = z + NEXUS_WIDTH / 2.0D;
                    double maxY = y + NEXUS_HEIGHT;
                    int x0 = net.minecraft.util.Mth.floor(minX), x1 = net.minecraft.util.Mth.floor(maxX);
                    int z0 = net.minecraft.util.Mth.floor(minZ), z1 = net.minecraft.util.Mth.floor(maxZ);
                    int y0 = net.minecraft.util.Mth.floor(y), y1 = net.minecraft.util.Mth.floor(maxY);
                    List<BlockPos> clears = new ArrayList<>();
                    boolean valid = true;
                    if (!nexusSupported(level, x, y, z, heart)) continue;
                    for (int cx = x0; cx <= x1 && valid; cx++) {
                        for (int cz = z0; cz <= z1 && valid; cz++) {
                            for (int cy = y0; cy <= y1; cy++) {
                                BlockPos p = new BlockPos(cx, cy, cz);
                                if (!level.hasChunkAt(p)) { valid = false; break; }
                                BlockState state = level.getBlockState(p);
                                if (state.getFluidState().is(net.minecraft.tags.FluidTags.LAVA)) { valid = false; break; }
                                if (state.getCollisionShape(level, p).isEmpty()) continue; // воздух, жидкости, ковры
                                if (p.equals(heart)) continue; // сердце снимается этой же транзакцией
                                if (reserved.contains(p)) { valid = false; break; } // спутник попадёт в AABB — положение небезопасно
                                if (isProtectedCell(state, level, p)
                                        || !com.carnis.mod.economy.DestructionFence.allowed(level, p)) { valid = false; break; }
                                clears.add(p);
                            }
                        }
                    }
                    if (!valid || clears.size() > 16) continue;
                    double dist = dx * dx + dz * dz + dy * dy;
                    sites.add(new SpawnSite(x, y, z, List.copyOf(clears), dyRank));
                    if (dist == 0.0D && clears.isEmpty()) return sites.get(sites.size() - 1);
                }
            }
        }
        if (sites.isEmpty()) return null;
        // Порядок: сначала приоритет dy-тира (dy=0 раньше dy=±1 раньше dy=±2),
        // внутри тира — меньше расчистки, затем ближе к сердцу.
        sites.sort(java.util.Comparator.comparingInt(SpawnSite::dyRank)
                .thenComparingInt((SpawnSite s) -> s.clearBlocks().size())
                .thenComparingDouble(s -> (s.x() - heart.getX() - 0.5D) * (s.x() - heart.getX() - 0.5D)
                        + (s.z() - heart.getZ() - 0.5D) * (s.z() - heart.getZ() - 0.5D)
                        + (s.y() - heart.getY()) * (s.y() - heart.getY())));
        return sites.get(0);
    }

    private void promotionBlocked(ServerLevel level, String reason) { promotionBlocked(level, reason, -1); }
    private void promotionBlocked(ServerLevel level, String reason, int eligible) {
        if (level.getGameTime() < nextPromotionBlockedLog) return;
        nextPromotionBlockedLog = level.getGameTime() + 400;
        com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=promotion_blocked heart={} hive={} reason={} eligible_candidates={}", worldPosition, economicHiveId(), reason, eligible);
    }

    private void metamorphose(ServerLevel level) {
        if (!economicIdentity.isValid()) return;
        if (economicIdentity.isBound()) {
            var data = com.carnis.mod.economy.HiveHeartExperiment.checked(level, this);
            if (data == null) return;
            long available = data.available(economicHiveId());
            long cost = com.carnis.mod.economy.HivePromotionJournal.INITIAL_NEXUS_COST;
            if (available < cost || available - cost < data.reserve(economicHiveId())) { promotionBlocked(level, "insufficient_funds"); return; }
        }
        Entity guardEntity = level.getEntity(sentinel);
        if (!(guardEntity instanceof HiveSentinelEntity guard) || !guard.isAlive()) return;
        var indexed = HiveNetwork.get(level).positions(HiveNetwork.Kind.INFECTION, worldPosition, 64);
        var selection = com.carnis.mod.economy.PromotionSatelliteSelector.select(indexed, promotionSatelliteCursor,
                p -> {
                    if (p.distSqr(worldPosition) < 48D * 48D || !level.hasChunkAt(p)
                            || !level.getBlockState(p).is(ModBlocks.LIVING_FLESH.get())) return false;
                    // Never infer ownership or load a chunk to create a satellite.
                    if (economicIdentity.isBound()) {
                        if (!economicHiveId().equals(com.carnis.mod.economy.SeedFleshEconomy.owner(level, p))) return false;
                    } else if (!com.carnis.mod.economy.LegacyHeartSiteFence.allowed(level, p)) return false;
                    return level.isEmptyBlock(p.above())
                            && level.getBlockState(p.below()).isFaceSturdy(level, p.below(), Direction.UP);
                }, (a, b) -> a.distSqr(b) >= 32D * 32D);
        promotionSatelliteCursor = selection.nextCursor();
        if (!selection.found()) {
            promotionBlocked(level, "insufficient_owned_satellites", selection.eligible()); return;
        }
        List<BlockPos> satellites = List.of(selection.first(), selection.second());

        // 1. План до мутаций: иначе плата может быть отменена половиной действий.
        SpawnSite site = findNexusSpawn(level, worldPosition, satellites);
        if (site == null) { promotionBlocked(level, "no_supported_safe_site"); return; }

        BlockPos first = satellites.get(0), second = satellites.get(1);
        if (economicIdentity.isBound()) {
            promoteBound(level, guard, first, second, site);
            return;
        }
        BlockState heartState = level.getBlockState(worldPosition);
        CompoundTag originalHeartData = saveWithoutMetadata();
        UUID inheritedEconomicHive = economicIdentity.isValid() ? economicIdentity.hive() : null;
        List<net.minecraft.util.Tuple<BlockPos, BlockState>> cleared = new ArrayList<>();

        // 2. Спутники.
        if (!level.setBlockAndUpdate(first, ModBlocks.PULSING_HEART.get().defaultBlockState())) return;
        if (!level.setBlockAndUpdate(second, ModBlocks.PULSING_HEART.get().defaultBlockState())) {
            level.setBlockAndUpdate(first, ModBlocks.LIVING_FLESH.get().defaultBlockState()); return;
        }
        // Prepare economic identity before removing the old heart or spawning a nexus.
        // Legacy/unbound hearts keep the old behavior; no new owner is guessed here.
        if (inheritedEconomicHive != null) {
            boolean bound = level.getBlockEntity(first) instanceof PulsingHeartBlockEntity firstChild
                    && level.getBlockEntity(second) instanceof PulsingHeartBlockEntity secondChild
                    && firstChild.bindEconomicIdentity(inheritedEconomicHive, UUID.randomUUID())
                    && secondChild.bindEconomicIdentity(inheritedEconomicHive, UUID.randomUUID());
            if (!bound) {
                level.setBlockAndUpdate(first, ModBlocks.LIVING_FLESH.get().defaultBlockState());
                level.setBlockAndUpdate(second, ModBlocks.LIVING_FLESH.get().defaultBlockState());
                return;
            }
        }
        // 3. Расчистка блоков, пересекающих хитбокс (только незащищённые).
        for (BlockPos p : site.clearBlocks()) {
            BlockState old = level.getBlockState(p);
            if (old.getCollisionShape(level, p).isEmpty()) continue;
            if (level.removeBlock(p, false)) cleared.add(new net.minecraft.util.Tuple<>(p, old));
        }
        // 4. Блок сердца снимается ДО спавна (именно он давал замуровку).
        level.removeBlock(worldPosition, false);
        // 5. Спавн нексуса; при любой неудаче — полный откат мира.
        CerebralNexusEntity nexus = ModEntities.CEREBRAL_NEXUS.get().create(level);
        boolean spawned = false;
        if (nexus != null && nexusSupported(level, site.x(), site.y(), site.z(), worldPosition)) {
            nexus.moveTo(site.x(), site.y(), site.z(), 0.0F, 0.0F);
            nexus.setPersistenceRequired();
            nexus.setBiomass(biomass - 200);
            boolean identityOk = inheritedEconomicHive == null || nexus.bindEconomicHive(inheritedEconomicHive);
            spawned = identityOk && level.addFreshEntity(nexus);
        }
        if (!spawned) {
            if (level.setBlock(worldPosition, heartState, 3)
                    && level.getBlockEntity(worldPosition) instanceof PulsingHeartBlockEntity restoredHeart) {
                restoredHeart.load(originalHeartData);
                restoredHeart.setChanged();
            }
            for (net.minecraft.util.Tuple<BlockPos, BlockState> entry : cleared) level.setBlock(entry.getA(), entry.getB(), 3);
            level.setBlockAndUpdate(first, ModBlocks.LIVING_FLESH.get().defaultBlockState());
            level.setBlockAndUpdate(second, ModBlocks.LIVING_FLESH.get().defaultBlockState());
            return;
        }
        com.carnis.mod.world.OrganRecoveryCooldown.bind(level, worldPosition, nexus.getUUID());
        for (BlockPos satellite : satellites) {
            if (level.getBlockEntity(satellite) instanceof PulsingHeartBlockEntity child)
                child.setCommandingNexus(nexus.getUUID());
        }
        guard.setOriginNexus(nexus.getUUID());
        level.playSound(null, worldPosition, ModSounds.AMALGAM_ROAR.get(), SoundSource.HOSTILE, 1.0F, 1.0F);
        level.sendParticles(ModParticles.BIOMASS_SPARK.get(), site.x(), site.y() + 0.7D,
                site.z(), 80, .6, .7, .6, .15);
        ProgressionEvents.awardNexusWitnessed(level, site.x(), site.y(), site.z());
    }
    /** The synchronous path is best effort, not an atomic world/ledger transaction. */
    private void promoteBound(ServerLevel level, HiveSentinelEntity guard, BlockPos first, BlockPos second, SpawnSite site) {
        var data = com.carnis.mod.economy.HiveHeartExperiment.checked(level, this);
        if (data == null) return;
        CerebralNexusEntity nexus = ModEntities.CEREBRAL_NEXUS.get().create(level);
        if (nexus == null) return;
        UUID hive = economicHiveId();
        if (!hive.equals(com.carnis.mod.economy.SeedFleshEconomy.owner(level, first))
                || !hive.equals(com.carnis.mod.economy.SeedFleshEconomy.owner(level, second))) return;
        var changes = new com.carnis.mod.world.PromotionWorldChanges(level);
        if (!changes.capture(first) || !changes.capture(second)) return;
        var plan = new com.carnis.mod.economy.HivePromotionJournal.Plan(UUID.randomUUID(), hive,
                worldPosition.asLong(), economicInstanceId(), first.asLong(), UUID.randomUUID(),
                second.asLong(), UUID.randomUUID(), nexus.getUUID(),
                com.carnis.mod.economy.HivePromotionJournal.INITIAL_NEXUS_COST);
        final com.carnis.mod.economy.HivePromotionJournal.Result result;
        try { result = data.preparePromotionDurably(plan); }
        catch (RuntimeException failure) {
            com.carnis.mod.CarnisMod.LOGGER.error("[CarnisEconomy] event=promotion_prepare_error hive={} tx={} parent={} error={} world_mutation_started=false",
                    hive, plan.tx(), worldPosition, failure.toString());
            return;
        }
        com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=promotion_prepare hive={} tx={} parent={} first={} second={} nexus={} cost={} result={} available={} reserve={}",
                hive, plan.tx(), worldPosition, first, second, plan.nexus(), plan.cost(), result, data.available(hive), data.reserve(hive));
        if (result != com.carnis.mod.economy.HivePromotionJournal.Result.APPLIED) return;
        boolean inserted = false, attemptedInsertion = false, rollbackOk = false;
        com.carnis.mod.world.HivePromotionRuntime.enter();
        try {
            if (!changes.unchanged(first) || !changes.unchanged(second)) {
                // No mutation attempted; do not restore over somebody else's change.
                var abort = data.abortPromotion(plan.tx(), com.carnis.mod.economy.HivePromotionJournal.Evidence.ORIGINAL_ONLY);
                if (abort != com.carnis.mod.economy.HivePromotionJournal.Result.APPLIED)
                    throw new IllegalStateException("promotion preflight abort: " + abort);
                data.flushDurably();
                return;
            }
            boolean ok = changes.set(first, ModBlocks.PULSING_HEART.get().defaultBlockState());
            if (ok && !changes.unchanged(second)) {
                // Callback mutated another owner's state after the first write. Do not overwrite it.
                com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=promotion_uncertain hive={} tx={} reason=second_changed pending=true", hive, plan.tx());
                return;
            }
            ok = ok && changes.set(second, ModBlocks.PULSING_HEART.get().defaultBlockState());
            PulsingHeartBlockEntity a = level.getBlockEntity(first) instanceof PulsingHeartBlockEntity h ? h : null;
            PulsingHeartBlockEntity b = level.getBlockEntity(second) instanceof PulsingHeartBlockEntity h ? h : null;
            ok = ok && a != null && b != null && a.bindEconomicIdentity(hive, plan.firstInstance())
                    && b.bindEconomicIdentity(hive, plan.secondInstance());
            if (ok) for (BlockPos p : site.clearBlocks()) {
                if (!level.hasChunkAt(p)) { ok = false; break; }
                if (!level.getBlockState(p).getCollisionShape(level, p).isEmpty()
                        && !changes.set(p, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState())) { ok = false; break; }
            }
            if (ok) ok = changes.set(worldPosition, net.minecraft.world.level.block.Blocks.AIR.defaultBlockState());
            if (ok) ok = nexusSupported(level, site.x(), site.y(), site.z(), worldPosition);
            if (ok) {
                nexus.moveTo(site.x(), site.y(), site.z(), 0.0F, 0.0F);
                nexus.setPersistenceRequired();
                // Bound nexus uses the hive registry; it receives no independent wallet.
                ok = nexus.bindEconomicHive(hive);
            }
            if (ok) { attemptedInsertion = true; inserted = level.addFreshEntity(nexus); }
            if (!inserted) {
                rollbackOk = changes.rollback();
                if (rollbackOk) {
                    var abort = data.abortPromotion(plan.tx(), com.carnis.mod.economy.HivePromotionJournal.Evidence.ORIGINAL_ONLY);
                    if (abort != com.carnis.mod.economy.HivePromotionJournal.Result.APPLIED)
                        throw new IllegalStateException("promotion abort: " + abort);
                    data.flushDurably();
                }
                com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=promotion_rollback hive={} tx={} rollback={} inserted={} pending={}",
                        hive, plan.tx(), rollbackOk, inserted, data.hasPendingPromotion(hive));
                return;
            }
            var finish = data.finishPromotion(plan.tx(), com.carnis.mod.economy.HivePromotionJournal.Evidence.TRANSFORMED);
            if (finish != com.carnis.mod.economy.HivePromotionJournal.Result.APPLIED)
                throw new IllegalStateException("promotion commit: " + finish);
            data.flushDurably();
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=promotion_committed hive={} tx={} nexus={} first={} second={} cost={} available={} reserve={} world_save_atomic=false",
                    hive, plan.tx(), plan.nexus(), first, second, plan.cost(), data.available(hive), data.reserve(hive));
            com.carnis.mod.world.OrganRecoveryCooldown.bind(level, worldPosition, nexus.getUUID());
            a.setCommandingNexus(nexus.getUUID()); b.setCommandingNexus(nexus.getUUID());
            guard.setOriginNexus(nexus.getUUID());
            level.playSound(null, worldPosition, ModSounds.AMALGAM_ROAR.get(), SoundSource.HOSTILE, 1.0F, 1.0F);
            level.sendParticles(ModParticles.BIOMASS_SPARK.get(), site.x(), site.y() + 0.7D, site.z(), 80, .6, .7, .6, .15);
            ProgressionEvents.awardNexusWitnessed(level, site.x(), site.y(), site.z());
        } catch (RuntimeException failure) {
            // An exception during entity insertion may occur after insertion. Do not
            // discard, refund or infer absence in that case; leave PREPARED for inspection.
            com.carnis.mod.CarnisMod.LOGGER.error("[CarnisEconomy] event=promotion_exception hive={} tx={} attemptedInsertion={} inserted={} pending={} error={}",
                    hive, plan.tx(), attemptedInsertion, inserted, data.hasPendingPromotion(hive), failure.toString());
            throw failure;
        } finally { com.carnis.mod.world.HivePromotionRuntime.exit(); }
    }
    @Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "pulse_controller", 0, state -> state.setAndContinue(PULSE_ANIMATION)));
    }
    @Override public AnimatableInstanceCache getAnimatableInstanceCache() { return animationCache; }
}
