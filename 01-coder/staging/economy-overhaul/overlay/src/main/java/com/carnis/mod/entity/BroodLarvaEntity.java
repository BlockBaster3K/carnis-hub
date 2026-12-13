package com.carnis.mod.entity;

import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.ecology.MaggotForaging;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.init.ModFluids;
import com.carnis.mod.init.ModParticles;
import com.carnis.mod.init.ModSounds;
import com.carnis.mod.world.HiveNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.network.syncher.EntityDataAccessor;
import net.minecraft.network.syncher.EntityDataSerializers;
import net.minecraft.network.syncher.SynchedEntityData;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.ai.attributes.AttributeSupplier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.FloatGoal;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.ai.goal.WaterAvoidingRandomStrollGoal;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.event.ForgeEventFactory;
import software.bernie.geckolib.animatable.GeoEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;

import javax.annotation.Nullable;
import java.util.Collections;
import java.util.EnumSet;
import java.util.List;

/**
 * Личинка-отпрыск (Brood Larva), 3.17.0.
 *
 * Улей порождает её ценой биомассы (Пульсирующее Сердце: brood_larva_cost,
 * лимит brood_larva_cap в радиусе 48 блоков). Она — живой строительный
 * организм: доползает до нужного узла и превращает его в улучшенную
 * структуру, после чего растворяется в ней.
 *
 * Еда (2026-12-01, 4.6.2): даже без строительной задачи личинка идёт к ближайшему
 * подходящему предмету — любое сырое мясо и вся сырая рыба (тег carnis:raw_meats
 * + #forge:raw_meats + гнилая плоть + готовое мясо — тот же набор, что ест личинка
 * биомассы, см. MaggotForaging.isEdibleMeat) — и съедает его (40 тиков,
 * +5 биомассы в запас Улья). Приоритет ниже строительства, выше блуждания.
 *
 * Приоритеты (радиус поиска — config brood_larva_task_radius, 2026-11-29):
 *  1. Бассейн → Бездная Пасть (замена в том же месте, заполнение бассейна желудочным соком);
 *  2. Око Разума → Всевидящее Око (замена);
 *  3. Нервный Столп → Нервный Купол (замена + панцирь);
 *  4. Участок плоти → Желудочная купель: вровень с полом 3×3 литра желудочного
 *     сока внутри плотиной плиты 5×5 (нижний слой 5×5 — твёрдый), вход открыт сверху;
 *  5. Участок живой плоти → Дозорная Игла (SPIRE_FLESH ×2 + SENTINEL_SPIRE НАД плотью);
 *  6. Участок плоти → Шипастая Плета (THORN_WHIP НАД плотью + THORN_WHIP_TIP), не более 3 на улей;
 *  7. Останки с происхождением → кормление через квитанцию (личинка НЕ растворяется);
 *  8. Росток спор → Споровик (Spore Bloomer): росток полностью перезаписывается
 *     анимированным ГеккоЛиб-блок-сущностью `spore_bloomer` (гриб художника,
 *     циан-свечение). Процедурный столб из плоти убран (ТЗ 2026-12-01).
 *     Функции: плотный споровый морок, скрывающий наземных мобов от стрел
 *     игроков в радиусе 32 (ПВО); аэродром Небокрылов под куполом; удушение
 *     незащищённого игрока (без шлема/фильтра); эрупция раз в 120–200 тиков
 *     бьёт врагов Улья в радиусе 12 блоков («Споровое удушье», Wither I);
 *  9. Нервный мох → Синаптический пилон ровно 4 блока (BASE/LOWER/UPPER/CROWN) —
 *     орган Улья, ретранслятор; аура Скорости для членов Улья;
 * 10. Жилевые шипы → Рёберный бастион (линия из 5 реберных оград сквозь шипы,
 *     ось выбирается по числу свободных клеток) — защита периметра;
 *  4b. Пустулы → компактный желудочный бассейн 3×3 (с 4.6.1: центр — желудочный
 *      сок вровень, кольцо — кислотная плоть), регистрируется как бассейн:
 *      переваривание, Амальгама, Плоторождённые и Небокрыл.
 *
 * Органы личинки (купель, игла, плеть) соблюдают минимальную дистанцию между
 * органами (config organ_min_spacing, по умолчанию 7, Чебышёв) — как и органы
 * сердца. Раньше проверка использовалась только сердцем, и плети отпрыска
 * вставали вплотную к Бездной Пасти (2026-11-29).
 */
public final class BroodLarvaEntity extends Monster implements GeoEntity, HivemindLinkedMob {
    private static final String ORIGIN = "carnis:spawn_origin";
    private static final EntityDataAccessor<Integer> ACTION = SynchedEntityData.defineId(
            BroodLarvaEntity.class, EntityDataSerializers.INT);
    private static final RawAnimation IDLE = RawAnimation.begin().thenLoop("animation.scion_larva.idle");
    private static final RawAnimation CRAWL = RawAnimation.begin().thenLoop("animation.scion_larva.crawl");
    private static final RawAnimation BUILD = RawAnimation.begin().thenLoop("animation.scion_larva.bite");
    private static final long ABANDON_COOLDOWN_TICKS = 6000L;

    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private long rescanAfter;
    // Transient per-position cooldowns: try other candidates rather than repeatedly choosing one unreachable site.
    private final java.util.Map<BlockPos, Long> abandonedTargets = new java.util.HashMap<>();
    private boolean blocked(BlockPos pos, ServerLevel level) {
        return abandonedTargets.getOrDefault(pos, 0L) > level.getGameTime();
    }
    @Nullable private BlockPos nearestEligible(ServerLevel level, HiveNetwork.Kind kind, BlockPos origin, int radius) {
        BlockPos best = null; double distance = Double.MAX_VALUE;
        for (BlockPos p : HiveNetwork.get(level).positions(kind, origin, radius)) {
            if (!level.hasChunkAt(p) || blocked(p, level)) continue;
            BlockState state = level.getBlockState(p);
            boolean valid = switch (kind) {
                case POOL -> state.is(ModBlocks.STOMACH_POOL.get())
                        && com.carnis.mod.economy.BasinEconomy.mayUpgradePhysical(level, p, this);
                case EYE -> state.is(ModBlocks.HIVE_EYE.get())
                        && com.carnis.mod.economy.EyeEconomy.mayUpgrade(level, p, this);
                case PILLAR -> state.is(ModBlocks.NERVE_PILLAR.get())
                        && com.carnis.mod.economy.DomeEconomy.mayUpgrade(level, p, this);
                case REMAINS -> com.carnis.mod.world.HiveRemainsSettlement.mayConsume(level, this, p);
                default -> false;
            };
            double d = p.distSqr(origin);
            var recoveryKind = switch (kind) {
                case POOL -> com.carnis.mod.world.OrganRecoveryCooldown.Kind.MAW;
                case EYE -> com.carnis.mod.world.OrganRecoveryCooldown.Kind.ALL_SEEING_EYE;
                case PILLAR -> com.carnis.mod.world.OrganRecoveryCooldown.Kind.DOME;
                default -> null;
            };
            if (valid && d < distance && (recoveryKind == null || recoveryReady(level, p, recoveryKind))) {
                best = p; distance = d;
            }
        }
        return best;
    }
    private int meatSearchCooldown;

    private enum BuildType { MAW, EYE, DOME, BASIN, PUSTULE_BASIN, SPIRE, WHIP, REMAINS,
            SPORE_BLOOMER, PYLON, RIB }

    private record BuildTask(BuildType type, BlockPos target) { }

    private record MutationTargets(BlockPos moss, BlockPos spikes) { }

    public BroodLarvaEntity(EntityType<? extends Monster> type, Level level) { super(type, level); }

    @Override protected void defineSynchedData() {
        super.defineSynchedData();
        entityData.define(ACTION, 0);
    }

    public static AttributeSupplier.Builder createAttributes() {
        return Monster.createMonsterAttributes()
                .add(Attributes.MAX_HEALTH, 14.0D)
                .add(Attributes.MOVEMENT_SPEED, 0.22D)
                .add(Attributes.KNOCKBACK_RESISTANCE, 0.4D);
    }

    public void setSpawnOrigin(BlockPos origin) {
        getPersistentData().putLong(ORIGIN, origin.asLong());
    }

    public double spawnOriginDistanceSquared(BlockPos pos) {
        BlockPos origin = spawnOrigin();
        return origin == null ? pos.distSqr(blockPosition()) : origin.distSqr(pos);
    }

    @Nullable public BlockPos spawnOrigin() {
        return getPersistentData().contains(ORIGIN) ? BlockPos.of(getPersistentData().getLong(ORIGIN)) : null;
    }

    private BlockPos originOrSelf() {
        BlockPos origin = spawnOrigin();
        return origin != null ? origin : blockPosition();
    }

    @Override protected void registerGoals() {
        goalSelector.addGoal(0, new FloatGoal(this));
        goalSelector.addGoal(1, new BuildStructureGoal());
        // Item stacks have no prey provenance yet: do not consume and credit the legacy dimension wallet.
        // Re-enable only when item receipts are accounted by the same prey ledger.
        goalSelector.addGoal(3, new WaterAvoidingRandomStrollGoal(this, 0.8D));
    }

    @Override public boolean requiresCustomPersistence() { return true; }

    @Override public boolean removeWhenFarAway(double distanceToClosestPlayer) { return false; }

    @Override protected void customServerAiStep() {
        if (spawnOrigin() == null) setSpawnOrigin(blockPosition());
        super.customServerAiStep();
    }

    @Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "locomotion", 2, state -> state.setAndContinue(
                entityData.get(ACTION) == 1 ? BUILD : state.isMoving() ? CRAWL : IDLE)));
    }

    @Override public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }

    private boolean mayWork() {
        return isAlive() && level() instanceof ServerLevel server
                && ForgeEventFactory.getMobGriefingEvent(server, this);
    }

    private static int taskRadius() {
        return CarnisConfig.SERVER.broodLarvaTaskRadius.get();
    }

    private static boolean isKnown(ServerLevel server, HiveNetwork.Kind kind, BlockPos origin, int radius) {
        return !HiveNetwork.get(server).positions(kind, origin, radius).isEmpty();
    }

    /** Only this builder's hive may satisfy its upgraded-organ duplicate guard. */
    private boolean hasKnownUpgrade(ServerLevel server, HiveNetwork.Kind kind, BlockPos origin, int radius) {
        return com.carnis.mod.economy.HiveUpgradePresence.blocks(server, this,
                HiveNetwork.get(server).positions(kind, origin, radius));
    }

    /** Позиции организованных структур Улья, от которых личинка держит дистанцию. */
    private java.util.List<BlockPos> organPositions(ServerLevel server, BlockPos origin) {
        java.util.List<BlockPos> organs = new java.util.ArrayList<>();
        var index = HiveNetwork.get(server);
        int radius = Math.max(64, taskRadius());
        for (HiveNetwork.Kind kind : new HiveNetwork.Kind[]{
                HiveNetwork.Kind.EYE, HiveNetwork.Kind.ALL_SEEING_EYE,
                HiveNetwork.Kind.POOL, HiveNetwork.Kind.MAW,
                HiveNetwork.Kind.PILLAR, HiveNetwork.Kind.DOME,
                HiveNetwork.Kind.SPIRE, HiveNetwork.Kind.WHIP,
                HiveNetwork.Kind.SYNAPTIC_PYLON,
                HiveNetwork.Kind.RIB_BARRICADE, HiveNetwork.Kind.SPORE_CANOPY }) {
            organs.addAll(index.positions(kind, origin, radius));
        }
        net.minecraft.world.phys.AABB guards = new net.minecraft.world.phys.AABB(origin).inflate(64.0D);
        for (HiveSentinelEntity guard : server.getEntitiesOfClass(HiveSentinelEntity.class, guards,
                e -> e.isAlive() && e.blockPosition().distSqr(origin) <= 64.0D * 64.0D)) {
            organs.add(guard.blockPosition());
        }
        return organs;
    }

    /** Чебышёвская дистанция от кандидата до ближайшего органа; соблюдается config organ_min_spacing. */
    private boolean respectsOrganSpacing(BlockPos candidate, java.util.List<BlockPos> organs) {
        int spacing = CarnisConfig.SERVER.organMinSpacing.get();
        if (spacing <= 0) return true;
        for (BlockPos organ : organs) {
            int dx = Math.abs(organ.getX() - candidate.getX());
            int dy = Math.abs(organ.getY() - candidate.getY());
            int dz = Math.abs(organ.getZ() - candidate.getZ());
            if (Math.max(dx, Math.max(dy, dz)) < spacing) return false;
        }
        return true;
    }

    private int whipCount(ServerLevel server, BlockPos origin, int radius) {
        return HiveNetwork.get(server).positions(HiveNetwork.Kind.WHIP, origin, radius).size();
    }

    @Nullable private BuildTask findTask(ServerLevel server) {
        BlockPos origin = originOrSelf();
        long now = server.getGameTime();
        if (now < rescanAfter) return null;
        rescanAfter = now + 40;
        abandonedTargets.entrySet().removeIf(entry -> entry.getValue() <= now);

        int radius = taskRadius();

        // 1) Бассейн → Пасть (если пасть ещё нет вблизи улья)
        if (recoveryReady(server, origin, com.carnis.mod.world.OrganRecoveryCooldown.Kind.MAW) && !hasKnownUpgrade(server, HiveNetwork.Kind.MAW, origin, 64)) {
            BlockPos pool = nearestEligible(server, HiveNetwork.Kind.POOL, origin, radius);
            if (pool != null) return new BuildTask(BuildType.MAW, pool);
        }
        // 2) Око → Всевидящее Око
        if (recoveryReady(server, origin, com.carnis.mod.world.OrganRecoveryCooldown.Kind.ALL_SEEING_EYE) && !hasKnownUpgrade(server, HiveNetwork.Kind.ALL_SEEING_EYE, origin, 64)) {
            BlockPos eye = nearestEligible(server, HiveNetwork.Kind.EYE, origin, radius);
            if (eye != null) return new BuildTask(BuildType.EYE, eye);
        }
        // 3) Столп → Нервный Купол
        if (recoveryReady(server, origin, com.carnis.mod.world.OrganRecoveryCooldown.Kind.DOME) && !hasKnownUpgrade(server, HiveNetwork.Kind.DOME, origin, 64)) {
            BlockPos pillar = nearestEligible(server, HiveNetwork.Kind.PILLAR, origin, radius);
            if (pillar != null) return new BuildTask(BuildType.DOME, pillar);
        }
        java.util.List<BlockPos> organs = null; // лениво — только когда нужен выбор площадки

        // 4) Желудочная купель (не больше одной на радиус задачи)
        if (!com.carnis.mod.world.CarnisWorldData.get(server).hasGastricBasinNear(origin, radius)) {
            organs = organPositions(server, origin);
            BlockPos basin = findBasinSite(server, origin, radius, organs);
            if (basin != null) return new BuildTask(BuildType.BASIN, basin);
        }
        // 4b) Эволюция скопления пустул (компактный бассейн гнезда;
        //     не строим, если такой бассейн уже рядом)
        if (!com.carnis.mod.world.CarnisWorldData.get(server).hasGastricBasinNear(origin, 48)) {
            if (organs == null) organs = organPositions(server, origin);
            BlockPos pustulePool = findPustuleSite(server, origin, radius, organs);
            if (pustulePool != null) return new BuildTask(BuildType.PUSTULE_BASIN, pustulePool);
        }
        // 5) Дозорная Игла на живой плоти (3 блока в высоту, над плотью)
        if (recoveryReady(server, origin, com.carnis.mod.world.OrganRecoveryCooldown.Kind.SPIRE) && !isKnown(server, HiveNetwork.Kind.SPIRE, origin, 64)) {
            if (organs == null) organs = organPositions(server, origin);
            BlockPos site = findFleshSite(server, origin, radius, 3, organs);
            if (site != null) return new BuildTask(BuildType.SPIRE, site);
        }
        // 6) Шипастая Плета (2 блока, над плотью), до 3 на улей
        if (whipCount(server, origin, radius) < 3) {
            if (organs == null) organs = organPositions(server, origin);
            BlockPos site = findFleshSite(server, origin, radius, 2, organs);
            if (site != null) return new BuildTask(BuildType.WHIP, site);
        }
        // 7) Поглощение останков (личинка не растворяется)
        BlockPos remains = nearestEligible(server, HiveNetwork.Kind.REMAINS, origin, radius);
        if (remains != null) return new BuildTask(BuildType.REMAINS, remains);
        if (organs == null) organs = organPositions(server, origin);
        // 8) Росток спор → Споровик (единая анимированная сущность гриба)
        BlockPos bloomerSite = findSporeBloomerSite(server, origin, radius, organs);
        if (bloomerSite != null) return new BuildTask(BuildType.SPORE_BLOOMER, bloomerSite);
        // 9) Нервный мох → Синаптический пилон (всегда 4 блока)
        MutationTargets mutations = findMutationTargets(server, origin, radius, organs);
        if (mutations.moss() != null && respectsOrganSpacing(mutations.moss(), organs)) {
            return new BuildTask(BuildType.PYLON, mutations.moss());
        }
        // 10) Жилевые шипы → Рёберный бастион (линия 5)
        if (mutations.spikes() != null && respectsOrganSpacing(mutations.spikes(), organs)) {
            return new BuildTask(BuildType.RIB, mutations.spikes());
        }
        return null;
    }

    /** Ближайший участок живой плоти с нужным числом свободных клеток над ним и дистанцией от органов. */
    @Nullable private BlockPos findFleshSite(ServerLevel server, BlockPos origin, int radius, int clearance,
                                             java.util.List<BlockPos> organs) {
        List<BlockPos> flesh = HiveNetwork.get(server).positions(HiveNetwork.Kind.INFECTION, origin, radius);
        Collections.shuffle(flesh);
        BlockPos best = null;
        double bestDistance = Double.MAX_VALUE;
        for (BlockPos pos : flesh) {
            if (!server.hasChunkAt(pos)) continue;
            if (!server.getBlockState(pos).is(ModBlocks.LIVING_FLESH.get())) continue;
            boolean clear = true;
            for (int i = 1; i <= clearance; i++) {
                BlockPos up = pos.above(i);
                if (!server.isEmptyBlock(up)) { clear = false; break; }
            }
            if (!clear) continue;
            if (blocked(pos, server) || !respectsOrganSpacing(pos, organs)) continue;
            double d = pos.distSqr(origin);
            boolean eligible = clearance == 3
                    ? recoveryReady(server, pos, com.carnis.mod.world.OrganRecoveryCooldown.Kind.SPIRE)
                        && com.carnis.mod.economy.SpireEconomy.mayBuild(server, pos, this)
                    : clearance == 2 && com.carnis.mod.economy.WhipEconomy.mayBuild(server, pos, this);
            if (d < bestDistance && eligible) {
                bestDistance = d; best = pos;
            }
        }
        return best;
    }

    /**
     * Место под Желудочную купель: плита 5×5 из живой плоти на одном уровне,
     * нижний слой 5×5 — твёрдый (сок не просочится вниз), центр 3×3 обращён в
     * кислоту вровень с полом. Клетки над центральной 3×3 должны быть свободны —
     * иначе Око не сможет загонять добычу в купель. Плоть останется кольцом.
     */
    @Nullable private BlockPos findBasinSite(ServerLevel server, BlockPos origin, int radius,
                                             java.util.List<BlockPos> organs) {
        List<BlockPos> flesh = HiveNetwork.get(server).positions(HiveNetwork.Kind.INFECTION, origin, radius);
        BlockPos best = null;
        double bestDistance = Double.MAX_VALUE;
        for (BlockPos floor : flesh) {
            if (!server.hasChunkAt(floor)) continue;
            if (!server.getBlockState(floor).is(ModBlocks.LIVING_FLESH.get())) continue;
            if (!server.isEmptyBlock(floor.above())) continue; // раннее отсечение: вход сверху должен быть открыт
            boolean floorOk = true;
            for (int dx = -2; dx <= 2 && floorOk; dx++) {
                for (int dz = -2; dz <= 2; dz++) {
                    BlockPos cell = floor.offset(dx, 0, dz);
                    if (!server.hasChunkAt(cell) || !server.getBlockState(cell).is(ModBlocks.LIVING_FLESH.get())) {
                        floorOk = false;
                        break;
                    }
                    if (!server.getBlockState(cell.below()).isSolidRender(server, cell.below())) {
                        floorOk = false;
                        break;
                    }
                }
            }
            if (!floorOk) continue;
            boolean clearOk = true;
            for (int dx = -1; dx <= 1 && clearOk; dx++) {
                for (int dz = -1; dz <= 1; dz++) {
                    BlockState st = server.getBlockState(floor.offset(dx, 1, dz));
                    if (!st.isAir() && !st.canBeReplaced()) { clearOk = false; break; }
                }
            }
            if (!clearOk) continue;
            if (blocked(floor, server) || !respectsOrganSpacing(floor, organs)
                    || !com.carnis.mod.economy.BasinEconomy.mayBuildBasin(server, floor, this, true)) continue;
            double d = floor.distSqr(origin);
            if (d < bestDistance) { bestDistance = d; best = floor; }
        }
        return best;
    }

    private static boolean isAirOrReplaceable(ServerLevel server, BlockPos pos) {
        BlockState state = server.getBlockState(pos);
        return state.isAir() || state.canBeReplaced();
    }

    /**
     * Площадка Споровика: росток спор с тремя свободными клетками над ним
     * (визуал гриба вырастает на ~3.8 блока). Старый росток при мутации
     * перезаписывается блоком Споровика целиком.
     */
    private boolean isSporeBloomerSiteValid(ServerLevel server, BlockPos sprout,
                                            @Nullable java.util.List<BlockPos> organs) {
        if (!server.hasChunkAt(sprout)) return false;
        if (!server.getBlockState(sprout).is(ModBlocks.SPORE_SPROUT.get())) return false;
        for (int dy = 1; dy <= 3; dy++) {
            if (!isAirOrReplaceable(server, sprout.above(dy))) return false;
        }
        return organs == null || respectsOrganSpacing(sprout, organs);
    }

    /** Ближайший валидный росток спор под Споровик. */
    @Nullable private BlockPos findSporeBloomerSite(ServerLevel server, BlockPos origin, int radius,
                                                    java.util.List<BlockPos> organs) {
        List<BlockPos> flesh = HiveNetwork.get(server).positions(HiveNetwork.Kind.INFECTION, origin, radius);
        Collections.shuffle(flesh);
        BlockPos best = null;
        double bestDistance = Double.MAX_VALUE;
        for (BlockPos p : flesh) {
            if (!server.hasChunkAt(p)) continue;
            if (!server.getBlockState(p).is(ModBlocks.LIVING_FLESH.get())) continue;
            BlockPos above = p.above();
            if (!server.hasChunkAt(above)) continue;
            if (!server.getBlockState(above).is(ModBlocks.SPORE_SPROUT.get())) continue;
            if (blocked(above, server) || !isSporeBloomerSiteValid(server, above, organs)
                    || !com.carnis.mod.economy.BloomerEconomy.mayBuild(server, above, this)) continue;
            double d = above.distSqr(origin);
            if (d < bestDistance) { bestDistance = d; best = above; }
        }
        return best;
    }

    /** Площадка пилона: нервный мох в клетке, над ним три свободные клетки. */
    private static boolean isPylonSiteValid(ServerLevel server, BlockPos moss) {
        if (!server.hasChunkAt(moss)) return false;
        if (!server.getBlockState(moss).is(ModBlocks.NEURAL_MOSS.get())) return false;
        for (int dy = 1; dy <= 3; dy++) {
            if (!isAirOrReplaceable(server, moss.above(dy))) return false;
        }
        return true;
    }

    /** Ближайшие цели меметических мутаций на/вблизи плоти (мох, шипы). */
    private MutationTargets findMutationTargets(ServerLevel server, BlockPos origin, int radius, java.util.List<BlockPos> organs) {
        List<BlockPos> flesh = HiveNetwork.get(server).positions(HiveNetwork.Kind.INFECTION, origin, radius);
        BlockPos bestMoss = null, bestSpikes = null;
        double dMoss = Double.MAX_VALUE, dSpikes = Double.MAX_VALUE;
        for (BlockPos p : flesh) {
            if (!server.hasChunkAt(p)) continue;
            if (!server.getBlockState(p).is(ModBlocks.LIVING_FLESH.get())) continue;
            BlockPos above = p.above();
            if (!server.hasChunkAt(above)) continue;
            if (blocked(above, server) || !respectsOrganSpacing(above, organs)) continue;
            BlockState st = server.getBlockState(above);
            double d = above.distSqr(origin);
            if (st.is(ModBlocks.NEURAL_MOSS.get()) && isPylonSiteValid(server, above)
                    && com.carnis.mod.economy.SynapticPylonEconomy.mayBuild(server, above, this) && d < dMoss) {
                bestMoss = above; dMoss = d;
            } else if (st.is(ModBlocks.SINEW_SPIKES.get()) && com.carnis.mod.economy.RibEconomy.chooseAxis(server, above, this) != null && d < dSpikes) {
                bestSpikes = above; dSpikes = d;
            }
        }
        return new MutationTargets(bestMoss, bestSpikes);
    }

    /** Ближайшее скопление пустул для компактного желудочного бассейна (поверх плоти). */
    @Nullable private BlockPos findPustuleSite(ServerLevel server, BlockPos origin, int radius,
                                               java.util.List<BlockPos> organs) {
        List<BlockPos> flesh = HiveNetwork.get(server).positions(HiveNetwork.Kind.INFECTION, origin, radius);
        Collections.shuffle(flesh);
        BlockPos best = null;
        double bestDistance = Double.MAX_VALUE;
        for (BlockPos p : flesh) {
            if (!server.hasChunkAt(p)) continue;
            if (!server.getBlockState(p).is(ModBlocks.LIVING_FLESH.get())) continue;
            BlockPos above = p.above();
            if (!server.hasChunkAt(above)) continue;
            if (!server.getBlockState(above).is(ModBlocks.PUSTULE_CLUSTER.get())) continue;
            if (blocked(above, server) || !isPustuleBasinSiteValid(server, above, organs)
                    || !com.carnis.mod.economy.BasinEconomy.mayBuildBasin(server, above, this, false)) continue;
            double d = above.distSqr(origin);
            if (d < bestDistance) { bestDistance = d; best = above; }
        }
        return best;
    }

    /** Площадка компактного бассейна: кольцо 3×3 из плоти/пустул твёрдо лежит на низу, верх открыт. */
    private boolean isPustuleBasinSiteValid(ServerLevel server, BlockPos pos,
                                        @Nullable java.util.List<BlockPos> organs) {
        BlockState center = server.getBlockState(pos);
        if (!(center.is(ModBlocks.PUSTULE_CLUSTER.get()) || center.is(ModBlocks.LIVING_FLESH.get())
                || center.isAir() || center.canBeReplaced())) {
            return false;
        }
        for (int dx = -1; dx <= 1; dx++) {
            for (int dz = -1; dz <= 1; dz++) {
                BlockPos cell = pos.offset(dx, 0, dz);
                if (!server.hasChunkAt(cell)) return false;
                boolean isCenter = dx == 0 && dz == 0;
                BlockState ring = server.getBlockState(cell);
                // Кольцо: плоть/пустула/кислотная плоть, либо заменяемая флора (росток/мох/трава) —
                // бассейн «вырастает» из скопления и поглощает флору вокруг себя.
                if (!isCenter && !(ring.is(ModBlocks.LIVING_FLESH.get()) || ring.is(ModBlocks.PUSTULE_CLUSTER.get())
                        || ring.is(ModBlocks.ACID_FLESH.get())) && !ring.canBeReplaced()) {
                    return false;
                }
                if (!server.getBlockState(cell.below()).isSolidRender(server, cell.below())) return false;
                if (!isAirOrReplaceable(server, cell.above())) return false;
            }
        }
        return organs == null || respectsOrganSpacing(pos, organs);
    }

    /**
     * Проверка площадки желудочной купели (см. {@code build} case BASIN):
     * центр 3×3 — желудочный сок вровень с полом (или уже залитая плоть/сок),
     * кольцо 5×5 — живая плоть, низ — твёрдый слой, верх открыт для 3×3 центра.
     */
    private boolean isBasinSiteValid(ServerLevel server, BlockPos pos) {
        for (int dx = -2; dx <= 2; dx++) {
            for (int dz = -2; dz <= 2; dz++) {
                BlockPos cell = pos.offset(dx, 0, dz);
                if (!server.hasChunkAt(cell)) return false;
                boolean ring = Math.max(Math.abs(dx), Math.abs(dz)) == 2;
                BlockState here = server.getBlockState(cell);
                if (ring) {
                    if (!here.is(ModBlocks.LIVING_FLESH.get())) return false;
                } else if (!here.is(ModBlocks.LIVING_FLESH.get()) && !here.is(ModBlocks.GASTRIC_ACID.get())) {
                    return false; // центр мог быть уже заполнен соком при отложенной постройке
                }
                if (!server.getBlockState(cell.below()).isSolidRender(server, cell.below())) return false;
                if (ring) continue;
                BlockState above = server.getBlockState(cell.above());
                if (!above.isAir() && !above.canBeReplaced()) return false;
            }
        }
        return true;
    }

    private boolean recoveryReady(ServerLevel server, BlockPos origin, com.carnis.mod.world.OrganRecoveryCooldown.Kind kind) {
        return com.carnis.mod.world.OrganRecoveryCooldown.ready(server, origin, kind);
    }
    private boolean isTaskValid(ServerLevel server, BuildTask task) {
        BlockPos pos = task.target();
        var recoveryKind = switch (task.type()) {
            case MAW -> com.carnis.mod.world.OrganRecoveryCooldown.Kind.MAW;
            case EYE -> com.carnis.mod.world.OrganRecoveryCooldown.Kind.ALL_SEEING_EYE;
            case DOME -> com.carnis.mod.world.OrganRecoveryCooldown.Kind.DOME;
            case SPIRE -> com.carnis.mod.world.OrganRecoveryCooldown.Kind.SPIRE;
            default -> null;
        };
        if (recoveryKind != null && (!recoveryReady(server, originOrSelf(), recoveryKind)
                || !recoveryReady(server, pos, recoveryKind))) return false;
        if (!server.hasChunkAt(pos) || server.isOutsideBuildHeight(pos)) return false;
        BlockState state = server.getBlockState(pos);
        return switch (task.type()) {
            case MAW -> state.is(ModBlocks.STOMACH_POOL.get())
                    && com.carnis.mod.economy.BasinEconomy.mayUpgradePhysical(server, pos, this);
            case EYE -> state.is(ModBlocks.HIVE_EYE.get())
                    && com.carnis.mod.economy.EyeEconomy.mayUpgrade(server, pos, this);
            case DOME -> state.is(ModBlocks.NERVE_PILLAR.get())
                    && com.carnis.mod.economy.DomeEconomy.mayUpgrade(server, pos, this);
            case BASIN -> isBasinSiteValid(server, pos)
                    && com.carnis.mod.economy.BasinEconomy.mayBuildBasin(server, pos, this, true);
            case SPIRE -> com.carnis.mod.economy.SpireEconomy.mayBuild(server, pos, this);
            case WHIP -> whipCount(server, originOrSelf(), taskRadius()) < 3
                    && com.carnis.mod.economy.WhipEconomy.mayBuild(server, pos, this);
            case REMAINS -> com.carnis.mod.world.HiveRemainsSettlement.mayConsume(server, this, pos);
            case SPORE_BLOOMER -> isSporeBloomerSiteValid(server, pos, null)
                    && com.carnis.mod.economy.BloomerEconomy.mayBuild(server, pos, this);
            case PYLON -> isPylonSiteValid(server, pos)
                    && com.carnis.mod.economy.SynapticPylonEconomy.mayBuild(server, pos, this);
            case RIB -> com.carnis.mod.economy.RibEconomy.chooseAxis(server, pos, this) != null;
            case PUSTULE_BASIN -> isPustuleBasinSiteValid(server, pos, null)
                    && com.carnis.mod.economy.BasinEconomy.mayBuildBasin(server, pos, this, false);
        };
    }

    private boolean build(ServerLevel server, BuildTask task) {
        BlockPos pos = task.target();
        switch (task.type()) {
            case MAW -> {
                var upgrade = com.carnis.mod.economy.BasinEconomy.beginUpgrade(server, pos, this);
                if (upgrade == null) return false;
                boolean changed;
                try { changed = server.setBlockAndUpdate(pos, ModBlocks.ABYSSAL_MAW.get().defaultBlockState()); }
                catch (RuntimeException failure) {
                    com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=upgrade_exception pos={} hive={} tx={} error={} held=true",
                            pos, upgrade.hive(), upgrade.tx(), failure.toString());
                    throw failure;
                }
                if (!changed) {
                    // A failed setBlock can still have invoked callbacks; outcome is uncertain.
                    com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=upgrade_uncertain pos={} hive={} tx={} reason=set_failed held=true", pos, upgrade.hive(), upgrade.tx());
                    return false;
                }
                if (!server.getBlockState(pos).is(ModBlocks.ABYSSAL_MAW.get())
                        || !(server.getBlockEntity(pos) instanceof com.carnis.mod.block.entity.AbyssalMawBlockEntity)
                        || !com.carnis.mod.economy.BasinEconomy.registerPhysicalFromMember(server, pos, this)
                        || com.carnis.mod.economy.BasinEconomy.binding(server, pos) == null
                        || upgrade.instance().equals(com.carnis.mod.economy.BasinEconomy.binding(server, pos).instance())) {
                    com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=upgrade_uncertain pos={} hive={} tx={} reason=bind_failed held=true", pos, upgrade.hive(), upgrade.tx());
                    return false;
                }
                if (!com.carnis.mod.economy.BasinEconomy.settleUpgrade(server, pos, upgrade, true)) return false;
                // Желудочный сок заполняет соседние источники воды (радиус 3).
                for (BlockPos p : BlockPos.betweenClosed(pos.offset(-3, -1, -3), pos.offset(3, 1, 3))) {
                    var fluid = server.getFluidState(p);
                    if (fluid.is(net.minecraft.tags.FluidTags.WATER) && fluid.isSource()) {
                        server.setBlockAndUpdate(p, ModFluids.GASTRIC_ACID_SOURCE.get()
                                .defaultFluidState().createLegacyBlock());
                    }
                }
                server.sendParticles(net.minecraft.core.particles.ParticleTypes.BUBBLE_POP,
                        pos.getX() + 0.5D, pos.getY() + 0.6D, pos.getZ() + 0.5D,
                        22, 0.3D, 0.2D, 0.3D, 0.03D);
            }
            case EYE -> {
                var upgrade = com.carnis.mod.economy.EyeEconomy.beginUpgrade(server, pos, this);
                if (upgrade == null) return false;
                boolean changed;
                try { changed = server.setBlockAndUpdate(pos, ModBlocks.ALL_SEEING_EYE.get().defaultBlockState()); }
                catch (RuntimeException failure) {
                    com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=eye_upgrade_exception pos={} hive={} tx={} error={} held=true",
                            pos, upgrade.hive(), upgrade.tx(), failure.toString());
                    throw failure;
                }
                if (!changed) {
                    com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=eye_upgrade_uncertain pos={} hive={} tx={} reason=set_failed held=true", pos, upgrade.hive(), upgrade.tx());
                    return false;
                }
                if (!server.getBlockState(pos).is(ModBlocks.ALL_SEEING_EYE.get())
                        || !(server.getBlockEntity(pos) instanceof com.carnis.mod.block.entity.AllSeeingEyeBlockEntity)
                        || !com.carnis.mod.economy.EyeEconomy.bindFromMember(server, pos, this)) {
                    com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=eye_upgrade_uncertain pos={} hive={} tx={} reason=bind_failed held=true", pos, upgrade.hive(), upgrade.tx());
                    return false;
                }
                if (!com.carnis.mod.economy.EyeEconomy.settleUpgrade(server, pos, upgrade, true)) return false;
                server.sendParticles(net.minecraft.core.particles.ParticleTypes.GLOW,
                        pos.getX() + 0.5D, pos.getY() + 0.6D, pos.getZ() + 0.5D, 18,
                        0.3D, 0.35D, 0.3D, 0.02D);
            }
            case DOME -> {
                if (!upgradePaidDome(server, pos)) return false;
                server.sendParticles(ModParticles.BIOMASS_SPARK.get(), pos.getX() + 0.5D, pos.getY() + 0.5D,
                        pos.getZ() + 0.5D, 20, 0.35D, 0.3D, 0.35D, 0.03D);
            }
            case BASIN -> {
                if (!buildPaidBasin(server, pos, 2)) return false;
                server.sendParticles(net.minecraft.core.particles.ParticleTypes.BUBBLE_POP,
                        pos.getX() + 0.5D, pos.getY() + 1.0D, pos.getZ() + 0.5D,
                        18, 0.5D, 0.15D, 0.5D, 0.03D);
            }
            case SPIRE -> {
                // The living-flesh support stays in place; only a bound builder may pay for the spire.
                if (!buildPaidSpire(server, pos)) return false;
                server.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                        pos.getX() + 0.5D, pos.getY() + 1.5D, pos.getZ() + 0.5D, 22,
                        0.3D, 0.6D, 0.3D, 0.03D);
            }
            case WHIP -> {
                if (!buildPaidWhip(server, pos)) return false;
                server.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                        pos.getX() + 0.5D, pos.getY() + 0.8D, pos.getZ() + 0.5D, 16,
                        0.25D, 0.4D, 0.25D, 0.03D);
            }
            case SPORE_BLOOMER -> {
                // Споровик (ТЗ заказчика 2026-12-01): росток НЕ остаётся под структурой —
                // он полностью перезаписывается ГеккоЛиб-блоком spore_bloomer.
                // Регистрируется в индексе Улья как купол (SporeBloomerBlock.onPlace →
                // HiveNetwork.observe): аэродром Небокрылов, ПВО-купол от стрел,
                // удушение незащищённого игрока (SporeCanopyEvents).
                if (!buildPaidBloomer(server, pos)) return false;
                server.playSound(null, pos, ModSounds.ACID_SPLASH.get(), SoundSource.BLOCKS, 1.2F, 0.8F);
                server.sendParticles(ModParticles.BIO_SPLATTER.get(),
                        pos.getX() + 0.5D, pos.getY() + 0.9D, pos.getZ() + 0.5D, 24,
                        0.45D, 0.5D, 0.45D, 0.12D);
            }
            case PYLON -> {
                if (!buildPaidSynapticPylon(server, pos)) return false;
                server.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                        pos.getX() + 0.5D, pos.getY() + 2.0D, pos.getZ() + 0.5D, 24,
                        0.35D, 1.2D, 0.35D, 0.04D);
            }
            case RIB -> {
                if (!buildPaidRib(server, pos)) return false;
                server.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                        pos.getX() + 0.5D, pos.getY() + 0.8D, pos.getZ() + 0.5D, 20,
                        0.9D, 0.4D, 0.9D, 0.03D);
            }
            case PUSTULE_BASIN -> {
                if (!buildPaidBasin(server, pos, 1)) return false;
                server.sendParticles(net.minecraft.core.particles.ParticleTypes.BUBBLE_POP,
                        pos.getX() + 0.5D, pos.getY() + 1.0D, pos.getZ() + 0.5D,
                        18, 0.5D, 0.15D, 0.5D, 0.03D);
            }
            case REMAINS -> { /* обрабатывается отдельно — личинка поглощает и работает дальше */ }
        }
        if (task.type() == BuildType.REMAINS) return false; // недостижимо, подстраховка
        server.playSound(null, pos, ModSounds.HIVE_PULSE.get(), SoundSource.BLOCKS, 1.1F, 0.9F);
        dissolve(server);
        return true;
    }

    /** The axis is fixed in the durable plan; adjacent fence states may update their connections. */
    private boolean buildPaidRib(ServerLevel server, BlockPos pos) {
        var axis = com.carnis.mod.economy.RibEconomy.chooseAxis(server, pos, this);
        if (axis == null) return false;
        var changes = new com.carnis.mod.world.PromotionWorldChanges(server);
        for (int i = -2; i <= 2; i++) if (!changes.capture(com.carnis.mod.economy.RibEconomy.cell(pos, axis, i))) return false;
        var ticket = com.carnis.mod.economy.RibEconomy.begin(server, pos, this, axis);
        if (ticket == null) return false;
        boolean unchanged = true;
        for (int i = -2; i <= 2; i++) unchanged &= changes.unchanged(com.carnis.mod.economy.RibEconomy.cell(pos, axis, i));
        if (!unchanged || !com.carnis.mod.economy.RibEconomy.start(server, pos, this, ticket)) {
            com.carnis.mod.economy.RibEconomy.cancelBeforeStart(server, pos, ticket);
            return false;
        }
        try {
            boolean placed = true;
            for (int i = -2; i <= 2; i++) {
                BlockPos cell = com.carnis.mod.economy.RibEconomy.cell(pos, axis, i);
                if (!changes.unchanged(cell)
                        || !com.carnis.mod.economy.RibEconomy.canPlacePart(server, pos, this, ticket, i)
                        || !changes.setMatching(cell, ModBlocks.RIB_BARRICADE.get().defaultBlockState(),
                                state -> state.is(ModBlocks.RIB_BARRICADE.get()))
                        || !com.carnis.mod.economy.RibEconomy.acceptPart(server, pos, this, ticket, i)) {
                    placed = false; break;
                }
            }
            if (placed && com.carnis.mod.economy.RibEconomy.bindBuilt(server, pos, this, ticket)
                    && com.carnis.mod.economy.RibEconomy.finish(server, pos, this, ticket)) return true;
            // Neighbor updates may alter fences or unrelated cells: preserve the ambiguous result.
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=rib_incomplete pos={} axis={} hive={} tx={} held=true manual_recovery=true",
                    pos, axis, ticket.hive(), ticket.tx());
            return false;
        } catch (RuntimeException failure) {
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=rib_exception pos={} axis={} hive={} tx={} reason={} held=true",
                    pos, axis, ticket.hive(), ticket.tx(), failure.toString());
            throw failure;
        }
    }

    /** setBlock does not call the pylon item's setPlacedBy: place and verify all four parts. */
    private boolean buildPaidSynapticPylon(ServerLevel server, BlockPos pos) {
        if (!com.carnis.mod.economy.SynapticPylonEconomy.mayBuild(server, pos, this)) return false;
        var changes = new com.carnis.mod.world.PromotionWorldChanges(server);
        for (int dy = 0; dy <= 3; dy++) if (!changes.capture(pos.above(dy))) return false;
        var ticket = com.carnis.mod.economy.SynapticPylonEconomy.begin(server, pos, this);
        if (ticket == null) return false;
        boolean unchanged = true;
        for (int dy = 0; dy <= 3; dy++) unchanged &= changes.unchanged(pos.above(dy));
        if (!unchanged || !com.carnis.mod.economy.SynapticPylonEconomy.start(server, pos, this, ticket)) {
            com.carnis.mod.economy.SynapticPylonEconomy.cancelBeforeStart(server, pos, ticket);
            return false;
        }
        var parts = new com.carnis.mod.block.SynapticPylonBlock.Part[] {
                com.carnis.mod.block.SynapticPylonBlock.Part.BASE, com.carnis.mod.block.SynapticPylonBlock.Part.LOWER,
                com.carnis.mod.block.SynapticPylonBlock.Part.UPPER, com.carnis.mod.block.SynapticPylonBlock.Part.CROWN };
        try {
            boolean placed = true;
            for (int dy = 0; dy < 4; dy++) {
                BlockPos cell = pos.above(dy);
                if (!changes.unchanged(cell)
                        || !com.carnis.mod.economy.SynapticPylonEconomy.canPlacePart(server, pos, this, ticket, dy)
                        || !changes.set(cell, ModBlocks.SYNAPTIC_PYLON.get().defaultBlockState()
                                .setValue(com.carnis.mod.block.SynapticPylonBlock.PART, parts[dy]))
                        || !com.carnis.mod.economy.SynapticPylonEconomy.acceptPart(server, pos, this, ticket, dy)) {
                    placed = false; break;
                }
            }
            if (placed && com.carnis.mod.economy.SynapticPylonEconomy.bindBuilt(server, pos, this, ticket)
                    && com.carnis.mod.economy.SynapticPylonEconomy.finish(server, pos, this, ticket)) return true;
            // Multipart callbacks may have changed other cells; do not roll them back blindly.
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=synaptic_pylon_incomplete pos={} hive={} tx={} held=true manual_recovery=true",
                    pos, ticket.hive(), ticket.tx());
            return false;
        } catch (RuntimeException failure) {
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=synaptic_pylon_exception pos={} hive={} tx={} reason={} held=true",
                    pos, ticket.hive(), ticket.tx(), failure.toString());
            throw failure;
        }
    }

    /** The sprout has its own BE and cooldown; never replace it without a durable hold. */
    private boolean buildPaidBloomer(ServerLevel server, BlockPos pos) {
        if (!com.carnis.mod.economy.BloomerEconomy.mayBuild(server, pos, this)) return false;
        var changes = new com.carnis.mod.world.PromotionWorldChanges(server);
        if (!changes.capture(pos)) return false;
        var ticket = com.carnis.mod.economy.BloomerEconomy.begin(server, pos, this);
        if (ticket == null) return false;
        if (!changes.unchanged(pos) || !com.carnis.mod.economy.BloomerEconomy.start(server, pos, this, ticket)) {
            com.carnis.mod.economy.BloomerEconomy.cancelBeforeStart(server, pos, ticket);
            return false;
        }
        try {
            boolean placed = changes.set(pos, ModBlocks.SPORE_BLOOMER.get().defaultBlockState());
            if (placed && com.carnis.mod.economy.BloomerEconomy.bindBuilt(server, pos, this, ticket)
                    && com.carnis.mod.economy.BloomerEconomy.finish(server, pos, this, ticket)) return true;
            // Callbacks can modify the cell and unrelated world state; leave uncertain results untouched.
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=bloomer_incomplete pos={} hive={} tx={} held=true manual_recovery=true",
                    pos, ticket.hive(), ticket.tx());
            return false;
        } catch (RuntimeException failure) {
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=bloomer_exception pos={} hive={} tx={} reason={} held=true",
                    pos, ticket.hive(), ticket.tx(), failure.toString());
            throw failure;
        }
    }

    /** Suppress the base's automatic tip and validate both cells around every callback. */
    private boolean buildPaidWhip(ServerLevel server, BlockPos support) {
        if (!com.carnis.mod.economy.WhipEconomy.mayBuild(server, support, this)) return false;
        var changes = new com.carnis.mod.world.PromotionWorldChanges(server);
        for (int dy = 1; dy <= 2; dy++) if (!changes.capture(support.above(dy))) return false;
        var ticket = com.carnis.mod.economy.WhipEconomy.begin(server, support, this);
        if (ticket == null) return false;
        boolean unchanged = true;
        for (int dy=1;dy<=2;dy++) unchanged &= changes.unchanged(support.above(dy));
        if (!unchanged || !com.carnis.mod.economy.WhipEconomy.start(server, support, this, ticket)) {
            com.carnis.mod.economy.WhipEconomy.cancelBeforeStart(server, support, ticket);
            return false;
        }
        try {
            boolean placed=true;
            for (int dy=1;dy<=2;dy++) {
                BlockPos cell=support.above(dy);
                if (!changes.unchanged(cell) || !com.carnis.mod.economy.WhipEconomy.canPlacePart(server,support,this,ticket,dy)) { placed=false; break; }
                boolean set = dy == 1
                        ? com.carnis.mod.economy.VerticalBuildFence.withManualWhipTip(server,cell,
                                () -> changes.set(cell,ModBlocks.THORN_WHIP.get().defaultBlockState()))
                        : changes.set(cell,ModBlocks.THORN_WHIP_TIP.get().defaultBlockState());
                if (!set || !com.carnis.mod.economy.WhipEconomy.acceptPart(server,support,this,ticket,dy)) { placed=false; break; }
            }
            if (placed && com.carnis.mod.economy.WhipEconomy.bindBuilt(server,support,this,ticket)
                    && com.carnis.mod.economy.WhipEconomy.finish(server,support,this,ticket)) return true;
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=whip_incomplete support={} hive={} tx={} held=true manual_recovery=true",
                    support, ticket.hive(), ticket.tx());
            return false;
        } catch (RuntimeException failure) {
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=whip_exception support={} hive={} tx={} reason={} held=true",
                    support, ticket.hive(), ticket.tx(), failure.toString());
            throw failure;
        }
    }

    /** Place and verify each level of the spire; no rollback after callbacks. */
    private boolean buildPaidSpire(ServerLevel server, BlockPos support) {
        if (!com.carnis.mod.economy.SpireEconomy.mayBuild(server, support, this)) return false;
        var changes = new com.carnis.mod.world.PromotionWorldChanges(server);
        for (int dy = 1; dy <= 3; dy++) if (!changes.capture(support.above(dy))) return false;
        var ticket = com.carnis.mod.economy.SpireEconomy.begin(server, support, this);
        if (ticket == null) return false;
        boolean unchanged = true;
        for (int dy=1;dy<=3;dy++) unchanged &= changes.unchanged(support.above(dy));
        if (!unchanged || !com.carnis.mod.economy.SpireEconomy.start(server, support, this, ticket)) {
            com.carnis.mod.economy.SpireEconomy.cancelBeforeStart(server, support, ticket);
            return false;
        }
        try {
            boolean placed=true;
            for (int dy=1;dy<=3;dy++) {
                BlockPos cell=support.above(dy);
                if (!changes.unchanged(cell) || !com.carnis.mod.economy.SpireEconomy.canPlacePart(server,support,this,ticket,dy)
                        || !changes.set(cell,dy == 3 ? ModBlocks.SENTINEL_SPIRE.get().defaultBlockState() : ModBlocks.SPIRE_FLESH.get().defaultBlockState())
                        || !com.carnis.mod.economy.SpireEconomy.acceptPart(server,support,this,ticket,dy)) { placed=false; break; }
            }
            if (placed && com.carnis.mod.economy.SpireEconomy.bindBuilt(server,support,this,ticket)
                    && com.carnis.mod.economy.SpireEconomy.finish(server,support,this,ticket)) return true;
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=spire_incomplete support={} hive={} tx={} held=true manual_recovery=true",
                    support, ticket.hive(), ticket.tx());
            return false;
        } catch (RuntimeException failure) {
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=spire_exception support={} hive={} tx={} reason={} held=true",
                    support, ticket.hive(), ticket.tx(), failure.toString());
            throw failure;
        }
    }

    /** Capture all cells before the core's onPlace builds its shell ring. */
    private boolean upgradePaidDome(ServerLevel server, BlockPos core) {
        if (!com.carnis.mod.economy.DomeEconomy.mayUpgrade(server, core, this)) return false;
        var changes = new com.carnis.mod.world.PromotionWorldChanges(server);
        if (!changes.capture(core)) return false;
        for (int dx : new int[] {-1, 1}) for (int dz : new int[] {-1, 1})
            if (!changes.capture(core.offset(dx, 0, dz))) return false;
        var ticket = com.carnis.mod.economy.DomeEconomy.begin(server, core, this);
        if (ticket == null) return false;
        boolean unchanged=changes.unchanged(core);
        for (int dx : new int[] {-1, 1}) for (int dz : new int[] {-1, 1})
            unchanged &= changes.unchanged(core.offset(dx, 0, dz));
        if (!unchanged || !com.carnis.mod.economy.DomeEconomy.start(server, core, this, ticket)) {
            com.carnis.mod.economy.DomeEconomy.settle(server, core, ticket, false, true);
            return false;
        }
        try {
            // Avoid the core's automatic callback; verify every shell just before replacement.
            boolean placed = com.carnis.mod.economy.DomeShellFence.withManualShells(server, core,
                    () -> changes.set(core, ModBlocks.NERVE_DOME_CORE.get().defaultBlockState()));
            if (placed) placed = com.carnis.mod.economy.DomeEconomy.acceptCore(server, core, this, ticket);
            outer: for (int dx : new int[] {-1, 1}) for (int dz : new int[] {-1, 1}) {
                if (!placed) break outer;
                BlockPos shell=core.offset(dx, 0, dz);
                if (!changes.unchanged(shell) || !com.carnis.mod.economy.DomeEconomy.canPlaceShell(server, core, shell, this, ticket)
                        || !changes.set(shell, ModBlocks.NERVE_DOME_SHELL.get().defaultBlockState())
                        || !com.carnis.mod.economy.DomeEconomy.acceptShell(server, core, shell, this, ticket)) {
                    placed=false; break outer;
                }
            }
            if (placed && com.carnis.mod.economy.DomeEconomy.bindBuilt(server, core, this, ticket)
                    && com.carnis.mod.economy.DomeEconomy.settle(server, core, ticket, true, false)) return true;
            // Do not overwrite cells a callback may have replaced; block restoration is not a rollback of side effects.
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=dome_incomplete pos={} hive={} tx={} held=true manual_recovery=true",
                    core, ticket.hive(), ticket.tx());
            return false;
        } catch (RuntimeException failure) {
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=dome_exception pos={} hive={} tx={} reason={} held=true",
                    core, ticket.hive(), ticket.tx(), failure.toString());
            throw failure;
        }
    }

    /** Synchronous construction; partial attempts retain the hold and are not automatically rolled back. */
    private boolean buildPaidBasin(ServerLevel server, BlockPos center, int radius) {
        if (!com.carnis.mod.economy.BasinEconomy.mayBuildBasin(server, center, this, radius == 2)) return false;
        var changes = new com.carnis.mod.world.PromotionWorldChanges(server);
        // Includes the visual transition BEs on living flesh; unrelated BEs are rejected by preflight.
        for (int dx = -radius; dx <= radius; dx++) for (int dz = -radius; dz <= radius; dz++)
            if (!changes.capture(center.offset(dx, 0, dz))) return false;
        var ticket = com.carnis.mod.economy.BasinEconomy.beginBasinBuild(server, center, this, radius == 2);
        if (ticket == null) return false;
        if (!com.carnis.mod.economy.BasinEconomy.startBasinBuild(server, center, this, ticket)) {
            com.carnis.mod.economy.BasinEconomy.settleBasinBuild(server, center, ticket, false, true);
            return false;
        }
        try {
            boolean ok = true;
            outer: for (int dx = -radius; dx <= radius; dx++) for (int dz = -radius; dz <= radius; dz++) {
                BlockPos cell = center.offset(dx, 0, dz);
                boolean ring = Math.max(Math.abs(dx), Math.abs(dz)) == radius;
                BlockState target = ring ? ModBlocks.ACID_FLESH.get().defaultBlockState()
                        : ModFluids.GASTRIC_ACID_SOURCE.get().defaultFluidState().createLegacyBlock();
                if (!changes.unchanged(cell)
                        || !com.carnis.mod.economy.BasinEconomy.canReplaceBasinCell(server, center, cell, ticket)
                        || !changes.set(cell, target)) { ok = false; break outer; }
            }
            if (ok) ok = com.carnis.mod.economy.BasinEconomy.bindBuiltBasin(server, center, this, ticket);
            if (!ok) {
                // A callback may have changed another captured cell or placed a new organ.
                // Do not overwrite it during rollback; fluids/side effects cannot be undone either.
                com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_build_incomplete basin={} hive={} tx={} held=true manual_recovery=true",
                        center, ticket.hive(), ticket.tx());
                return false;
            }
            return com.carnis.mod.economy.BasinEconomy.settleBasinBuild(server, center, ticket, true, false);
        } catch (RuntimeException failure) {
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=basin_build_exception basin={} hive={} tx={} error={} outcome=uncertain",
                    center, ticket.hive(), ticket.tx(), failure.toString());
            throw failure;
        }
    }

    /**
     * Поедание мяса: любое сырое мясо и любая сырая рыба (тег
     * {@code carnis:raw_meats}, сюда же входят {@code #forge:raw_meats} и
     * гнилая плоть) + готовое мясо — тот же набор, что у личинки биомассы
     * ({@link MaggotForaging#isEdibleMeat}). Личинка-отпрыск не добывает еду
     * сама, но если рядом лежит подходящий предмет — подходит и съедает его
     * (+5 биомассы в общий запас Улья).
     */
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
            if (!(level() instanceof ServerLevel server) || !mayWork() || tickCount < meatSearchCooldown) {
                return false;
            }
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
            if (!valid(target) || !level().isLoaded(target.blockPosition()) || !mayWork()) {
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
                    ItemStack stack = target.getItem();
                    stack.shrink(1);
                    if (stack.isEmpty()) target.discard(); else target.setItem(stack);
                    com.carnis.mod.world.CarnisWorldData.get((ServerLevel) level()).addBiomassPoints(5L);
                    com.carnis.mod.network.ModMessages.sendToPlayersInLevel((ServerLevel) level());
                    if (level() instanceof ServerLevel serverLevel) {
                        serverLevel.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                                target.getX(), target.getY() + 0.3D, target.getZ(),
                                12, 0.2D, 0.2D, 0.2D, 0.05D);
                    }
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

    /** Растворяется в выстроенной структуре: живые искры биомассы и исчезновение. */
    private void dissolve(ServerLevel server) {
        server.sendParticles(ModParticles.BIOMASS_SPARK.get(), getX(), getY() + 0.25D, getZ(),
                26, 0.35D, 0.3D, 0.35D, 0.05D);
        server.playSound(null, blockPosition(), ModSounds.PULSING_HEART_BEAT.get(), SoundSource.HOSTILE, 0.8F, 1.35F);
        discard();
    }

    /** Улиточный строитель: один отпрыск — одна структура. */
    private final class BuildStructureGoal extends Goal {
        private BuildTask task;
        private int elapsed;
        private BlockPos stuckSample;
        private int stuckTicks;

        private BuildStructureGoal() { setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK)); }

        @Override public boolean canUse() {
            if (!(level() instanceof ServerLevel server) || !mayWork()) return false;
            if (task == null || !isTaskValid(server, task)) {
                task = findTask(server);
            }
            return task != null && isTaskValid(server, task);
        }

        @Override public void start() {
            elapsed = 0;
            stuckSample = null;
            stuckTicks = 0;
            getNavigation().moveTo(task.target().getX() + 0.5D, task.target().getY(), task.target().getZ() + 0.5D, 1.0D);
        }

        @Override public boolean canContinueToUse() {
            return task != null && level().isLoaded(task.target())
                    && level() instanceof ServerLevel server && isTaskValid(server, task)
                    && mayWork() && elapsed < 1200;
        }

        @Override public boolean requiresUpdateEveryTick() { return true; }

        @Override public void stop() {
            getNavigation().stop();
            entityData.set(ACTION, 0);
        }

        @Override public void tick() {
            if (task == null || !(level() instanceof ServerLevel server)) return;
            elapsed++;
            BlockPos target = task.target();
            if (!isTaskValid(server, task)) { task = null; stop(); return; }
            double distanceSquared = distanceToSqr(target.getX() + 0.5D, target.getY(), target.getZ() + 0.5D);

            // Поглощение останков: не растворяясь, берём пропитание и ищем дальше.
            if (task.type() == BuildType.REMAINS && distanceSquared <= 2.25D) {
                boolean consumed = com.carnis.mod.world.HiveRemainsSettlement.consume(server, BroodLarvaEntity.this, target);
                if (consumed) {
                    server.sendParticles(net.minecraft.core.particles.ParticleTypes.ITEM_SLIME,
                            target.getX() + 0.5D, target.getY() + 0.4D, target.getZ() + 0.5D,
                            12, 0.3D, 0.2D, 0.3D, 0.05D);
                    level().playSound(null, target, SoundEvents.SLIME_SQUISH, SoundSource.HOSTILE, 0.8F, 0.9F);
                }
                task = null;
                getNavigation().stop();
                entityData.set(ACTION, 0);
                rescanAfter = server.getGameTime() + 20; // быстро переоценить фронт работ
                return;
            }

            if (distanceSquared <= 2.25D) {
                entityData.set(ACTION, 1);
                getNavigation().stop();
                if (!build(server, task)) {
                    task = null;
                    rescanAfter = server.getGameTime() + 40;
                    stop();
                }
                return;
            }
            entityData.set(ACTION, 0);

            // --- Детекция застревания (заказчик 2026-11-29): личинка почти не
            // перемещается к цели — эскалируем меры вместо вечного стояния. ---
            BlockPos self = blockPosition();
            if (stuckSample == null || self.distSqr(stuckSample) >= 1.0D) {
                stuckSample = self.immutable();
                stuckTicks = 0;
            } else {
                stuckTicks++;
            }
            if (stuckTicks == 60) {
                // Толчок вверх и лёгкий шаг в сторону цели.
                net.minecraft.world.phys.Vec3 away = position().subtract(target.getX() + 0.5D, target.getY(), target.getZ() + 0.5D);
                double len = Math.sqrt(away.x * away.x + away.z * away.z);
                double nx = len > 1.0E-3D ? -away.x / len : 0.0D;
                double nz = len > 1.0E-3D ? -away.z / len : 0.0D;
                setDeltaMovement(nx * 0.25D, 0.45D, nz * 0.25D);
                hasImpulse = true;
                stuckSample = self.immutable();
            } else if (stuckTicks == 200) {
                // Попытка зайти сверху — часто перегородка на одну-две клетки.
                getNavigation().moveTo(target.getX() + 0.5D, target.getY() + 2.0D, target.getZ() + 0.5D, 1.0D);
            } else if (stuckTicks >= 400) {
                // Цель недостижима здесь и сейчас: бросаем её на пять минут и ищем новое дело.
                abandonedTargets.put(target.immutable(), server.getGameTime() + ABANDON_COOLDOWN_TICKS);
                task = null;
                stuckSample = null;
                stuckTicks = 0;
                getNavigation().stop();
                rescanAfter = server.getGameTime() + 20;
                return;
            }

            if (elapsed % 10 == 0) {
                getNavigation().moveTo(target.getX() + 0.5D, target.getY(), target.getZ() + 0.5D, 1.0D);
            }
        }
    }
}
