package com.carnis.mod.entity;

import com.carnis.mod.config.CarnisConfig;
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
 * Приоритеты (радиус поиска — config brood_larva_task_radius, 2026-11-29):
 *  1. Бассейн → Бездная Пасть (замена в том же месте, заполнение бассейна желудочным соком);
 *  2. Око Разума → Всевидящее Око (замена);
 *  3. Нервный Столп → Нервный Купол (замена + панцирь);
 *  4. Участок плоти → Желудочная купель: вровень с полом 3×3 литра желудочного
 *     сока внутри плотиной плиты 5×5 (нижний слой 5×5 — твёрдый), вход открыт сверху;
 *  5. Участок живой плоти → Дозорная Игла (SPIRE_FLESH ×2 + SENTINEL_SPIRE НАД плотью);
 *  6. Участок плоти → Шипастая Плета (THORN_WHIP НАД плотью + THORN_WHIP_TIP), не более 3 на улей;
 *  7. Останки (BIOMASS_REMAINS) → поглощение, +20 биомассы (личинка НЕ растворяется);
 *  8. Росток спор → Споровый Исполин (Spore Canopy): мощный полый ствол 2×2 из
 *     живой плоти (6 блоков), венчающийся шапкой 5×5/3×3/1 из мясных луковиц;
 *     с периметра свисают споровые жгуты. Функции: плотный споровый морок,
 *     скрывающий наземных мобов от стрел игроков в радиусе 32 (ПВО); аэродром
 *     Небокрылов под куполом; удушение незащищённого игрока (без шлема/фильтра);
 *  9. Нервный мох → Синаптический пилон ровно 4 блока (BASE/LOWER/UPPER/CROWN) —
 *     орган Улья, ретранслятор; аура Скорости для членов Улья;
 * 10. Жилевые шипы → Рёберный бастион (линия из 5 реберных оград сквозь шипы,
 *     ось выбирается по числу свободных клеток) — защита периметра;
 *  4b. Пустулы → Инкубационный котёл 3×3 (борта RIM/CORNER по таблице Artist,
 *      центр 1×1 — источник желудочного сока вровень), регистрируется как
 *      бассейн: переваривание, Амальгама, Плоторождённые и Небокрыл.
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
    private BlockPos abandonedTarget;
    private long abandonedUntil;

    private enum BuildType { MAW, EYE, DOME, BASIN, CRUCIBLE, SPIRE, WHIP, REMAINS,
            SPORE_CANOPY, PYLON, RIB }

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
        goalSelector.addGoal(2, new WaterAvoidingRandomStrollGoal(this, 0.8D));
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
                HiveNetwork.Kind.SYNAPTIC_PYLON, HiveNetwork.Kind.INCUBATION_CRUCIBLE,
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

        int radius = taskRadius();

        // 1) Бассейн → Пасть (если пасть ещё нет вблизи улья)
        if (!isKnown(server, HiveNetwork.Kind.MAW, origin, 64)) {
            BlockPos pool = HiveNetwork.nearestLoaded(server, HiveNetwork.Kind.POOL, origin, radius);
            if (pool != null) return new BuildTask(BuildType.MAW, pool);
        }
        // 2) Око → Всевидящее Око
        if (!isKnown(server, HiveNetwork.Kind.ALL_SEEING_EYE, origin, 64)) {
            BlockPos eye = HiveNetwork.nearestLoaded(server, HiveNetwork.Kind.EYE, origin, radius);
            if (eye != null) return new BuildTask(BuildType.EYE, eye);
        }
        // 3) Столп → Нервный Купол
        if (!isKnown(server, HiveNetwork.Kind.DOME, origin, 64)) {
            BlockPos pillar = HiveNetwork.nearestLoaded(server, HiveNetwork.Kind.PILLAR, origin, radius);
            if (pillar != null) return new BuildTask(BuildType.DOME, pillar);
        }
        java.util.List<BlockPos> organs = null; // лениво — только когда нужен выбор площадки

        // 4) Желудочная купель (не больше одной на радиус задачи)
        if (!com.carnis.mod.world.CarnisWorldData.get(server).hasGastricBasinNear(origin, radius)) {
            organs = organPositions(server, origin);
            BlockPos basin = findBasinSite(server, origin, radius, organs);
            if (basin != null) return new BuildTask(BuildType.BASIN, basin);
        }
        // 4b) Инкубационный котёл из скопления пустул (компактный бассейн гнезда;
        //     не строим, если крупный бассейн уже рядом)
        if (!isKnown(server, HiveNetwork.Kind.INCUBATION_CRUCIBLE, origin, 64)
                && !com.carnis.mod.world.CarnisWorldData.get(server).hasGastricBasinNear(origin, 48)) {
            if (organs == null) organs = organPositions(server, origin);
            BlockPos crucible = findPustuleSite(server, origin, radius, organs);
            if (crucible != null) return new BuildTask(BuildType.CRUCIBLE, crucible);
        }
        // 5) Дозорная Игла на живой плоти (3 блока в высоту, над плотью)
        if (!isKnown(server, HiveNetwork.Kind.SPIRE, origin, 64)) {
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
        BlockPos remains = HiveNetwork.nearestLoaded(server, HiveNetwork.Kind.REMAINS, origin, radius);
        if (remains != null) return new BuildTask(BuildType.REMAINS, remains);
        if (organs == null) organs = organPositions(server, origin);
        // 8) Росток спор → Споровый Исполин (ствол 2×2 h6, шапка 5×5/3×3/1)
        BlockPos canopy = findSporeCanopySite(server, origin, radius, organs);
        if (canopy != null) return new BuildTask(BuildType.SPORE_CANOPY, canopy);
        // 9) Нервный мох → Синаптический пилон (всегда 4 блока)
        MutationTargets mutations = findMutationTargets(server, origin, radius);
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
            if (!respectsOrganSpacing(pos, organs)) continue;
            double d = pos.distSqr(origin);
            if (d < bestDistance) { bestDistance = d; best = pos; }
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
            if (!respectsOrganSpacing(floor, organs)) continue;
            double d = floor.distSqr(origin);
            if (d < bestDistance) { bestDistance = d; best = floor; }
        }
        return best;
    }

    private static boolean isAirOrReplaceable(ServerLevel server, BlockPos pos) {
        BlockState state = server.getBlockState(pos);
        return state.isAir() || state.canBeReplaced();
    }

    /** Площадка Исполина: 2×2 ствол, шапка 5×5/3×3/1, жгуты по периметру (dy=5). */
    private boolean isSporeCanopySiteValid(ServerLevel server, BlockPos sprout,
                                           @Nullable java.util.List<BlockPos> organs) {
        if (!server.hasChunkAt(sprout)) return false;
        if (!server.getBlockState(sprout).is(ModBlocks.SPORE_SPROUT.get())) return false;
        // Ствол 2×2 (уровень 1..5) со сквозным полым каналом 1×1 строго по оси ростка
        // (клетка (0, dy, 0) остаётся открытой от ростка до жерла).
        for (int dy = 1; dy <= 5; dy++) {
            for (int dx = 0; dx <= 1; dx++) {
                for (int dz = 0; dz <= 1; dz++) {
                    BlockPos cell = sprout.offset(dx, dy, dz);
                    if (!server.hasChunkAt(cell)) return false;
                    BlockState st = server.getBlockState(cell);
                    if (dx == 0 && dz == 0) {
                        // Воздуховод канала: только открытая клетка.
                        if (!isAirOrReplaceable(server, cell)) return false;
                    } else if (!(st.is(ModBlocks.LIVING_FLESH.get()) || st.isAir() || st.canBeReplaced())) {
                        return false;
                    }
                }
            }
        }
        // Чаша: кольцо 5×5 на dy+6 и dy+7 (периметр — плоть; центр 3×3 открыт — жерло).
        for (int dy : new int[]{6, 7}) {
            for (int dx = -2; dx <= 2; dx++) {
                for (int dz = -2; dz <= 2; dz++) {
                    if (Math.max(Math.abs(dx), Math.abs(dz)) != 2) continue; // только периметр
                    BlockPos cell = sprout.offset(dx, dy, dz);
                    if (!server.hasChunkAt(cell) || !isAirOrReplaceable(server, cell)) return false;
                }
            }
            for (int dx = -1; dx <= 1; dx++) {
                for (int dz = -1; dz <= 1; dz++) {
                    BlockPos cell = sprout.offset(dx, dy, dz);
                    if (!server.hasChunkAt(cell) || !isAirOrReplaceable(server, cell)) return false;
                }
            }
        }
        // Макушка (dy+8): зубцы по углам, центр открыт — жерло уходит в ростк.
        for (int dx = -2; dx <= 2; dx += 4) {
            for (int dz = -2; dz <= 2; dz += 4) {
                BlockPos cell = sprout.offset(dx, 8, dz);
                if (!server.hasChunkAt(cell) || !isAirOrReplaceable(server, cell)) return false;
            }
        }
        return organs == null || respectsOrganSpacing(sprout, organs);
    }

    /** Ближайший валидный росток спор под Споровый Исполин. */
    @Nullable private BlockPos findSporeCanopySite(ServerLevel server, BlockPos origin, int radius,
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
            if (!isSporeCanopySiteValid(server, above, organs)) continue;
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

    /** Площадка бастиона: пять клеток в ряд сквозь шипы, ниже — твёрдые блоки. */
    private static BlockPos[] ribLine(ServerLevel server, BlockPos spikes) {
        int[][] axes = {{1, 0, 0}, {0, 0, 1}};
        for (int[] axis : axes) {
            BlockPos[] line = new BlockPos[5];
            boolean ok = true;
            for (int i = -2; i <= 2; i++) {
                BlockPos cell = spikes.offset(axis[0] * i, 0, axis[2] * i);
                if (!server.hasChunkAt(cell)) { ok = false; break; }
                if (i != 0 && !isAirOrReplaceable(server, cell)) { ok = false; break; }
                if (!server.getBlockState(cell.below()).isSolidRender(server, cell.below())) { ok = false; break; }
                line[i + 2] = cell;
            }
            if (ok) return line;
        }
        return null;
    }

    /** Ближайшие цели меметических мутаций на/вблизи плоти (мох, шипы). */
    private MutationTargets findMutationTargets(ServerLevel server, BlockPos origin, int radius) {
        List<BlockPos> flesh = HiveNetwork.get(server).positions(HiveNetwork.Kind.INFECTION, origin, radius);
        BlockPos bestMoss = null, bestSpikes = null;
        double dMoss = Double.MAX_VALUE, dSpikes = Double.MAX_VALUE;
        for (BlockPos p : flesh) {
            if (!server.hasChunkAt(p)) continue;
            if (!server.getBlockState(p).is(ModBlocks.LIVING_FLESH.get())) continue;
            BlockPos above = p.above();
            if (!server.hasChunkAt(above)) continue;
            BlockState st = server.getBlockState(above);
            double d = above.distSqr(origin);
            if (st.is(ModBlocks.NEURAL_MOSS.get()) && isPylonSiteValid(server, above) && d < dMoss) {
                bestMoss = above; dMoss = d;
            } else if (st.is(ModBlocks.SINEW_SPIKES.get()) && ribLine(server, above) != null && d < dSpikes) {
                bestSpikes = above; dSpikes = d;
            }
        }
        return new MutationTargets(bestMoss, bestSpikes);
    }

    /** Ближайшее скопление пустул для Инкубационного котла (поверх плоти). */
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
            if (!isCrucibleSiteValid(server, above, organs)) continue;
            double d = above.distSqr(origin);
            if (d < bestDistance) { bestDistance = d; best = above; }
        }
        return best;
    }

    /** Площадка котла: кольцо 3×3 из плоти/пустул твёрдо лежит на низу, верх открыт. */
    private boolean isCrucibleSiteValid(ServerLevel server, BlockPos pos,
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
                // Кольцо: плоть/пустула, либо заменяемая флора (росток/мох/трава) —
                // котёл «вырастает» из скопления и поглощает флору вокруг себя.
                if (!isCenter && !(ring.is(ModBlocks.LIVING_FLESH.get()) || ring.is(ModBlocks.PUSTULE_CLUSTER.get()))
                        && !ring.canBeReplaced()) {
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

    private boolean isTaskValid(ServerLevel server, BuildTask task) {
        BlockPos pos = task.target();
        if (!server.hasChunkAt(pos) || server.isOutsideBuildHeight(pos)) return false;
        BlockState state = server.getBlockState(pos);
        return switch (task.type()) {
            case MAW -> state.is(ModBlocks.STOMACH_POOL.get());
            case EYE -> state.is(ModBlocks.HIVE_EYE.get());
            case DOME -> state.is(ModBlocks.NERVE_PILLAR.get());
            case BASIN -> isBasinSiteValid(server, pos);
            case SPIRE -> state.is(ModBlocks.LIVING_FLESH.get())
                    && server.isEmptyBlock(pos.above()) && server.isEmptyBlock(pos.above(2)) && server.isEmptyBlock(pos.above(3));
            case WHIP -> state.is(ModBlocks.LIVING_FLESH.get())
                    && server.isEmptyBlock(pos.above()) && server.isEmptyBlock(pos.above(2));
            case REMAINS -> state.is(ModBlocks.BIOMASS_REMAINS.get());
            case SPORE_CANOPY -> isSporeCanopySiteValid(server, pos, null);
            case PYLON -> isPylonSiteValid(server, pos);
            case RIB -> ribLine(server, pos) != null;
            case CRUCIBLE -> isCrucibleSiteValid(server, pos, null);
        };
    }

    private void build(ServerLevel server, BuildTask task) {
        BlockPos pos = task.target();
        switch (task.type()) {
            case MAW -> {
                server.setBlockAndUpdate(pos, ModBlocks.ABYSSAL_MAW.get().defaultBlockState());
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
                server.setBlockAndUpdate(pos, ModBlocks.ALL_SEEING_EYE.get().defaultBlockState());
                server.sendParticles(net.minecraft.core.particles.ParticleTypes.GLOW,
                        pos.getX() + 0.5D, pos.getY() + 0.6D, pos.getZ() + 0.5D, 18,
                        0.3D, 0.35D, 0.3D, 0.02D);
            }
            case DOME -> {
                server.setBlockAndUpdate(pos, ModBlocks.NERVE_DOME_CORE.get().defaultBlockState());
                for (int dx : new int[]{-1, 1}) for (int dz : new int[]{-1, 1}) {
                    BlockPos shell = pos.offset(dx, 0, dz);
                    // Плотяные жилы заменяются панцирем (заказчик 2026-11-30).
                    if (server.isEmptyBlock(shell)
                            || com.carnis.mod.block.FleshVeinsBlock.isVein(server.getBlockState(shell)))
                        server.setBlockAndUpdate(shell, ModBlocks.NERVE_DOME_SHELL.get().defaultBlockState());
                }
                server.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                        pos.getX() + 0.5D, pos.getY() + 0.5D, pos.getZ() + 0.5D, 20,
                        0.35D, 0.3D, 0.35D, 0.03D);
            }
            case BASIN -> {
                // Желудочная купель: центр 3×3 вровень с полом обращён в желудочный сок,
                // кольцо 5×5 — живая плоть (остаётся), низ — твёрдый слой. Верх открыт.
                for (int dx = -2; dx <= 2; dx++) {
                    for (int dz = -2; dz <= 2; dz++) {
                        BlockPos cell = pos.offset(dx, 0, dz);
                        boolean ring = Math.max(Math.abs(dx), Math.abs(dz)) == 2;
                        if (!ring) {
                            server.setBlockAndUpdate(cell, ModFluids.GASTRIC_ACID_SOURCE.get()
                                    .defaultFluidState().createLegacyBlock());
                        } else if (!server.getBlockState(cell).is(ModBlocks.LIVING_FLESH.get())) {
                            server.setBlockAndUpdate(cell, ModBlocks.LIVING_FLESH.get().defaultBlockState());
                        }
                    }
                }
                // Купель зарегистрирована: Око будет загонять в неё существ,
                // а переваренные души станут зародышами Амальгамы.
                com.carnis.mod.world.CarnisWorldData.get(server).addGastricBasin(pos);
                server.sendParticles(net.minecraft.core.particles.ParticleTypes.BUBBLE_POP,
                        pos.getX() + 0.5D, pos.getY() + 1.0D, pos.getZ() + 0.5D,
                        18, 0.5D, 0.15D, 0.5D, 0.03D);
            }
            case SPIRE -> {
                // Орган ставится НА плоть, а не вместо неё (решение заказчика 2026-11-29).
                server.setBlockAndUpdate(pos.above(), ModBlocks.SPIRE_FLESH.get().defaultBlockState());
                server.setBlockAndUpdate(pos.above(2), ModBlocks.SPIRE_FLESH.get().defaultBlockState());
                server.setBlockAndUpdate(pos.above(3), ModBlocks.SENTINEL_SPIRE.get().defaultBlockState());
                server.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                        pos.getX() + 0.5D, pos.getY() + 1.5D, pos.getZ() + 0.5D, 22,
                        0.3D, 0.6D, 0.3D, 0.03D);
            }
            case WHIP -> {
                // Орган ставится НА плоть, а не вместо неё (решение заказчика 2026-11-29).
                // ThornWhipBlock.onPlace сам поставит наконечник плети над собой.
                server.setBlockAndUpdate(pos.above(), ModBlocks.THORN_WHIP.get().defaultBlockState());
                if (server.isEmptyBlock(pos.above(2))) {
                    server.setBlockAndUpdate(pos.above(2), ModBlocks.THORN_WHIP_TIP.get().defaultBlockState());
                }
                server.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                        pos.getX() + 0.5D, pos.getY() + 0.8D, pos.getZ() + 0.5D, 16,
                        0.25D, 0.4D, 0.25D, 0.03D);
            }
            case SPORE_CANOPY -> {
                // Споровый Исполин (ТЗ заказчика 2026-12-01): росток не исчезает,
                // а вырастает в мощную конструкцию. Ствол 2×2 из живой плоти
                // (5 уровней) со сквозным полым каналом 1×1 строго по оси
                // ростка; вершина — чаша/купол 5×5 из плоти (два ряда по
                // периметру), по углам dy+8 — зубцы; центр чаши и ствола
                // остаётся открытым жерлом, сквозь которое виден свечащийся
                // росток. Без луковиц и жгутов наверху — стены и вершина чистые.
                // Регистрируется в индексе Улья как купол (аэродром
                // Небокрылов, ПВО-купол от стрел, удушение без защиты).
                for (int dx = 0; dx <= 1; dx++) {
                    for (int dz = 0; dz <= 1; dz++) {
                        for (int dy = 1; dy <= 5; dy++) {
                            if (dx == 0 && dz == 0) continue; // сквозной канал 1×1 — ось исполина
                            setIfReplaceable(server, pos.offset(dx, dy, dz),
                                    ModBlocks.LIVING_FLESH.get().defaultBlockState());
                        }
                    }
                }
                // Чаша: периметр 5×5, два ряда (dy+6..dy+7); центр 3×3 — открытое жерло.
                BlockState flesh = ModBlocks.LIVING_FLESH.get().defaultBlockState();
                for (int dy : new int[]{6, 7}) {
                    for (int dx = -2; dx <= 2; dx++) {
                        for (int dz = -2; dz <= 2; dz++) {
                            if (Math.max(Math.abs(dx), Math.abs(dz)) == 2) {
                                setIfReplaceable(server, pos.offset(dx, dy, dz), flesh);
                            }
                            // Центр 3×3 чаши не трогаем — жерло держится на валидации площадки.
                        }
                    }
                }
                // Зубцы чаши по углам — чистая вершина 5×5.
                for (int dx = -2; dx <= 2; dx += 4) {
                    for (int dz = -2; dz <= 2; dz += 4) {
                        setIfReplaceable(server, pos.offset(dx, 8, dz), flesh);
                    }
                }
                // Канал 1×1 внутри ствола остаётся открытым; сам росток — основание исполина.
                if (server.getBlockEntity(pos) instanceof com.carnis.mod.block.entity.SporeSproutBlockEntity sprout) {
                    sprout.setCanopy(true);
                }
                // Вершина исполина — индексу Улья (охотятся Небокрылы, работает купол).
                com.carnis.mod.world.HiveNetwork.registerSporeCanopy(server, pos.offset(0, 8, 0));
                server.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                        pos.getX() + 0.5D, pos.getY() + 6.5D, pos.getZ() + 0.5D, 30,
                        0.8D, 1.0D, 0.8D, 0.04D);
                // Выдох жерла при рождении: миазма и споры.
                server.sendParticles(com.carnis.mod.init.ModParticles.MIASMA_CLOUD.get(),
                        pos.getX() + 0.5D, pos.getY() + 8.2D, pos.getZ() + 0.5D, 12,
                        0.35D, 0.25D, 0.35D, 0.03D);
                server.sendParticles(com.carnis.mod.init.ModParticles.SPORE_DRIFT.get(),
                        pos.getX() + 0.5D, pos.getY() + 8.4D, pos.getZ() + 0.5D, 16,
                        0.45D, 0.3D, 0.45D, 0.05D);
            }
            case PYLON -> {
                // Мох → Синаптический пилон ровно 4 блока (BASE/LOWER/UPPER/CROWN),
                // решение Директора 2026-11-30 «пилон H=4 всегда».
                server.setBlockAndUpdate(pos, ModBlocks.SYNAPTIC_PYLON.get().defaultBlockState()
                        .setValue(com.carnis.mod.block.SynapticPylonBlock.PART,
                                com.carnis.mod.block.SynapticPylonBlock.Part.BASE));
                setIfReplaceable(server, pos.above(), ModBlocks.SYNAPTIC_PYLON.get().defaultBlockState()
                        .setValue(com.carnis.mod.block.SynapticPylonBlock.PART,
                                com.carnis.mod.block.SynapticPylonBlock.Part.LOWER));
                setIfReplaceable(server, pos.above(2), ModBlocks.SYNAPTIC_PYLON.get().defaultBlockState()
                        .setValue(com.carnis.mod.block.SynapticPylonBlock.PART,
                                com.carnis.mod.block.SynapticPylonBlock.Part.UPPER));
                setIfReplaceable(server, pos.above(3), ModBlocks.SYNAPTIC_PYLON.get().defaultBlockState()
                        .setValue(com.carnis.mod.block.SynapticPylonBlock.PART,
                                com.carnis.mod.block.SynapticPylonBlock.Part.CROWN));
                server.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                        pos.getX() + 0.5D, pos.getY() + 2.0D, pos.getZ() + 0.5D, 24,
                        0.35D, 1.2D, 0.35D, 0.04D);
            }
            case RIB -> {
                // Шипы → Рёберный бастион: пять столбцов в ряд сквозь шипы.
                BlockPos[] line = ribLine(server, pos);
                if (line != null) {
                    for (BlockPos cell : line) {
                        server.setBlockAndUpdate(cell, ModBlocks.RIB_BARRICADE.get().defaultBlockState());
                    }
                }
                server.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                        pos.getX() + 0.5D, pos.getY() + 0.8D, pos.getZ() + 0.5D, 20,
                        0.9D, 0.4D, 0.9D, 0.03D);
            }
            case CRUCIBLE -> {
                // Пустулы → Инкубационный котёл 3×3: центр — желудочный сок
                // вровень, кольцо — RIM/CORNER (повороты по таблице Artist),
                // верх открыт. Котёл — компактный бассейн: в нём копится
                // переваривание (Амальгама/Плоторождённые/Небокрыл).
                server.setBlockAndUpdate(pos, ModFluids.GASTRIC_ACID_SOURCE.get()
                        .defaultFluidState().createLegacyBlock());
                for (int dx = -1; dx <= 1; dx++) {
                    for (int dz = -1; dz <= 1; dz++) {
                        if (dx == 0 && dz == 0) continue;
                        BlockPos cell = pos.offset(dx, 0, dz);
                        // Не затираем несменяемые блоки/контейнеры: только плоть/пустула/флора.
                        BlockState target = server.getBlockState(cell);
                        if (!target.canBeReplaced() && !target.is(ModBlocks.LIVING_FLESH.get())) continue;
                        var crucible = ModBlocks.INCUBATION_CRUCIBLE.get().defaultBlockState();
                        if (Math.abs(dx) == 1 && Math.abs(dz) == 1) {
                            // Углы: SE→east, SW→south, NW→west, NE→north (Таблица Artist §2.3).
                            net.minecraft.core.Direction facing = switch (dx + "_" + dz) {
                                case "1_1" -> net.minecraft.core.Direction.EAST;
                                case "-1_1" -> net.minecraft.core.Direction.SOUTH;
                                case "-1_-1" -> net.minecraft.core.Direction.WEST;
                                case "1_-1" -> net.minecraft.core.Direction.NORTH;
                                default -> throw new IllegalStateException("угол котлована вне периметра: " + dx + "," + dz);
                            };
                            server.setBlockAndUpdate(cell, crucible
                                    .setValue(com.carnis.mod.block.IncubationCrucibleBlock.PART,
                                            com.carnis.mod.block.IncubationCrucibleBlock.Part.CORNER)
                                    .setValue(com.carnis.mod.block.IncubationCrucibleBlock.FACING, facing));
                        } else {
                            // Борта: внешняя нормаль = направление от центра.
                            net.minecraft.core.Direction facing = dx == 1 ? net.minecraft.core.Direction.EAST
                                    : dx == -1 ? net.minecraft.core.Direction.WEST
                                    : dz == 1 ? net.minecraft.core.Direction.SOUTH
                                    : net.minecraft.core.Direction.NORTH;
                            server.setBlockAndUpdate(cell, crucible
                                    .setValue(com.carnis.mod.block.IncubationCrucibleBlock.PART,
                                            com.carnis.mod.block.IncubationCrucibleBlock.Part.RIM)
                                    .setValue(com.carnis.mod.block.IncubationCrucibleBlock.FACING, facing));
                        }
                    }
                }
                com.carnis.mod.world.CarnisWorldData.get(server).addGastricBasin(pos);
                server.sendParticles(net.minecraft.core.particles.ParticleTypes.BUBBLE_POP,
                        pos.getX() + 0.5D, pos.getY() + 1.0D, pos.getZ() + 0.5D,
                        18, 0.5D, 0.15D, 0.5D, 0.03D);
            }
            case REMAINS -> { /* обрабатывается отдельно — личинка поглощает и работает дальше */ }
        }
        if (task.type() == BuildType.REMAINS) return; // недостижимо, подстраховка
        server.playSound(null, pos, ModSounds.HIVE_PULSE.get(), SoundSource.BLOCKS, 1.1F, 0.9F);
        dissolve(server);
    }

    /** Кладёт блок только в пустую/заменяемую клетку (несущие не трогаем). */
    private static boolean setIfReplaceable(ServerLevel server, BlockPos target, BlockState state) {
        BlockState current = server.getBlockState(target);
        if (!current.isAir() && !current.canBeReplaced()) return false;
        server.setBlockAndUpdate(target, state);
        return true;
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
                if (task != null && abandonedTarget != null && task.target().equals(abandonedTarget)
                        && server.getGameTime() < abandonedUntil) {
                    // Цель, брошенную как недостижимую, не берём снова сразу.
                    task = null;
                }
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
                BlockState state = server.getBlockState(target);
                if (state.is(ModBlocks.BIOMASS_REMAINS.get()) && server.removeBlock(target, false)) {
                    com.carnis.mod.world.CarnisWorldData.get(server).addBiomassPoints(20L);
                    com.carnis.mod.network.ModMessages.sendToPlayersInLevel(server);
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
                build(server, task); // dissolve() удаляет сущность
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
                abandonedTarget = target.immutable();
                abandonedUntil = server.getGameTime() + ABANDON_COOLDOWN_TICKS;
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
