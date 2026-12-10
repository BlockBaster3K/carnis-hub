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
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.damagesource.DamageSource;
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
 *  7. Останки (BIOMASS_REMAINS) → поглощение, +20 биомассы (личинка НЕ растворяется);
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
                case POOL -> state.is(ModBlocks.STOMACH_POOL.get());
                case EYE -> state.is(ModBlocks.HIVE_EYE.get());
                case PILLAR -> state.is(ModBlocks.NERVE_PILLAR.get());
                case REMAINS -> state.is(ModBlocks.BIOMASS_REMAINS.get());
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
        goalSelector.addGoal(2, new EatMeatGoal());
        goalSelector.addGoal(3, new WaterAvoidingRandomStrollGoal(this, 0.8D));
    }

    // Свой голос: набор заражённого эндермита вместо человеческого «ох». Sound 4.11.0-p2.
    @Override protected SoundEvent getAmbientSound() { return HiveVoices.LARVA.ambient(); }
    @Override protected SoundEvent getHurtSound(DamageSource source) { return HiveVoices.LARVA.hurt(); }
    @Override protected SoundEvent getDeathSound() { return HiveVoices.LARVA.death(); }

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
        if (recoveryReady(server, origin, com.carnis.mod.world.OrganRecoveryCooldown.Kind.MAW) && !isKnown(server, HiveNetwork.Kind.MAW, origin, 64)) {
            BlockPos pool = nearestEligible(server, HiveNetwork.Kind.POOL, origin, radius);
            if (pool != null) return new BuildTask(BuildType.MAW, pool);
        }
        // 2) Око → Всевидящее Око
        if (recoveryReady(server, origin, com.carnis.mod.world.OrganRecoveryCooldown.Kind.ALL_SEEING_EYE) && !isKnown(server, HiveNetwork.Kind.ALL_SEEING_EYE, origin, 64)) {
            BlockPos eye = nearestEligible(server, HiveNetwork.Kind.EYE, origin, radius);
            if (eye != null) return new BuildTask(BuildType.EYE, eye);
        }
        // 3) Столп → Нервный Купол
        if (recoveryReady(server, origin, com.carnis.mod.world.OrganRecoveryCooldown.Kind.DOME) && !isKnown(server, HiveNetwork.Kind.DOME, origin, 64)) {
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
            if (d < bestDistance && (clearance != 3 || recoveryReady(server, pos,
                    com.carnis.mod.world.OrganRecoveryCooldown.Kind.SPIRE))) {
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
            if (blocked(floor, server) || !respectsOrganSpacing(floor, organs)) continue;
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
            if (blocked(above, server) || !isSporeBloomerSiteValid(server, above, organs)) continue;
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
            if (st.is(ModBlocks.NEURAL_MOSS.get()) && isPylonSiteValid(server, above) && d < dMoss) {
                bestMoss = above; dMoss = d;
            } else if (st.is(ModBlocks.SINEW_SPIKES.get()) && ribLine(server, above) != null && d < dSpikes) {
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
            if (blocked(above, server) || !isPustuleBasinSiteValid(server, above, organs)) continue;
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
            case MAW -> state.is(ModBlocks.STOMACH_POOL.get());
            case EYE -> state.is(ModBlocks.HIVE_EYE.get());
            case DOME -> state.is(ModBlocks.NERVE_PILLAR.get());
            case BASIN -> isBasinSiteValid(server, pos);
            case SPIRE -> state.is(ModBlocks.LIVING_FLESH.get())
                    && server.isEmptyBlock(pos.above()) && server.isEmptyBlock(pos.above(2)) && server.isEmptyBlock(pos.above(3));
            case WHIP -> state.is(ModBlocks.LIVING_FLESH.get())
                    && server.isEmptyBlock(pos.above()) && server.isEmptyBlock(pos.above(2));
            case REMAINS -> state.is(ModBlocks.BIOMASS_REMAINS.get());
            case SPORE_BLOOMER -> isSporeBloomerSiteValid(server, pos, null);
            case PYLON -> isPylonSiteValid(server, pos);
            case RIB -> ribLine(server, pos) != null;
            case PUSTULE_BASIN -> isPustuleBasinSiteValid(server, pos, null);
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
                // кольцо 5×5 — кислотная плоть (стенки), низ — твёрдый слой. Верх открыт.
                for (int dx = -2; dx <= 2; dx++) {
                    for (int dz = -2; dz <= 2; dz++) {
                        BlockPos cell = pos.offset(dx, 0, dz);
                        boolean ring = Math.max(Math.abs(dx), Math.abs(dz)) == 2;
                        if (!ring) {
                            server.setBlockAndUpdate(cell, ModFluids.GASTRIC_ACID_SOURCE.get()
                                    .defaultFluidState().createLegacyBlock());
                        } else if (!server.getBlockState(cell).is(ModBlocks.ACID_FLESH.get())) {
                            server.setBlockAndUpdate(cell, ModBlocks.ACID_FLESH.get().defaultBlockState());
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
            case SPORE_BLOOMER -> {
                // Споровик (ТЗ заказчика 2026-12-01): росток НЕ остаётся под структурой —
                // он полностью перезаписывается ГеккоЛиб-блоком spore_bloomer.
                // Регистрируется в индексе Улья как купол (SporeBloomerBlock.onPlace →
                // HiveNetwork.observe): аэродром Небокрылов, ПВО-купол от стрел,
                // удушение незащищённого игрока (SporeCanopyEvents).
                server.setBlockAndUpdate(pos, ModBlocks.SPORE_BLOOMER.get().defaultBlockState());
                server.playSound(null, pos, ModSounds.ACID_SPLASH.get(), SoundSource.BLOCKS, 1.2F, 0.8F);
                server.sendParticles(ModParticles.BIO_SPLATTER.get(),
                        pos.getX() + 0.5D, pos.getY() + 0.9D, pos.getZ() + 0.5D, 24,
                        0.45D, 0.5D, 0.45D, 0.12D);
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
            case PUSTULE_BASIN -> {
                // Пустулы → компактный желудочный бассейн 3×3: центр — желудочный сок
                // вровень, кольцо — кислотная плоть, верх открыт. Бассейн копит
                // переваривание (Амальгама/Плоторождённые/Небокрыл).
                server.setBlockAndUpdate(pos, ModFluids.GASTRIC_ACID_SOURCE.get()
                        .defaultFluidState().createLegacyBlock());
                for (int dx = -1; dx <= 1; dx++) {
                    for (int dz = -1; dz <= 1; dz++) {
                        if (dx == 0 && dz == 0) continue;
                        BlockPos cell = pos.offset(dx, 0, dz);
                        // Не затираем несменяемые блоки/контейнеры: только плоть/пустула/флора/кислотная плоть.
                        BlockState target = server.getBlockState(cell);
                        if (target.is(ModBlocks.ACID_FLESH.get())) continue;
                        if (!target.canBeReplaced() && !target.is(ModBlocks.LIVING_FLESH.get())
                                && !target.is(ModBlocks.PUSTULE_CLUSTER.get())) continue;
                        server.setBlockAndUpdate(cell, ModBlocks.ACID_FLESH.get().defaultBlockState());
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
