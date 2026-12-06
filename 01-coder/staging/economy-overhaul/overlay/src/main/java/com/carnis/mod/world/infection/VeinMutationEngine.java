package com.carnis.mod.world.infection;

import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.init.ModSounds;
import com.carnis.mod.network.ModMessages;
import com.carnis.mod.world.CarnisWorldData;
import com.carnis.mod.init.ModBlockTags;
import com.carnis.mod.world.HiveNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceKey;
import net.minecraft.sounds.SoundSource;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.MultifaceBlock;
import net.minecraft.world.level.block.state.BlockState;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.WeakHashMap;

/**
 * Bounded, random-tick-driven vein growth and observed-coverage mutation.
 *
 * <p>Тиры жил ведёт {@link VeinTierEngine}: здесь только точки роста и
 * отсечения. Разделение важно — этот класс про «где появится жила», а тир
 * про «насколько она налилась».
 */
public final class VeinMutationEngine {
    private static final int ANCHOR_RADIUS = 4;
    private static final long MUTATION_TICKS = 200L;
    private static final long BIOMASS_COST = 5L;
    private static final int MAX_TRACKED = 10000;
    /**
     * Дальность действия Улья: в этой сфере вокруг Сердца/Нексуса плоть растит
     * жилы и поглощает блоки. Дальше — «дальние уголки» заражения бездействуют
     * (2026-11-29): Улей развивает прежде всего область вокруг якоря.
     */
    private static final int SPREAD_HEART_RADIUS = 64;
    /** Сколько очагов плоти получают толчок при появлении сердца. */
    private static final int HEART_BEAT_BURST = 8;
    private static final Direction[] DIRECTIONS = Direction.values();
    private static final Map<net.minecraft.server.MinecraftServer, LinkedHashMap<Key, Observation>> TRACKED = new WeakHashMap<>();

    private VeinMutationEngine() { }

    private record Key(ResourceKey<Level> dimension, BlockPos pos) { }
    private record Observation(BlockState host, int faces, long since) { }
    private record PaidObservation(BlockState host, int faces, BlockPos source, java.util.UUID sourceId,
                                   java.util.UUID bufferId, java.util.UUID hive, long since) { }
    private static final Map<net.minecraft.server.MinecraftServer, LinkedHashMap<Key, PaidObservation>> PAID_TRACKED = new WeakHashMap<>();
    private enum Anchor { FOUND, MISSING, UNKNOWN }

    public static void tickVein(ServerLevel level, BlockPos pos, BlockState state, RandomSource random) {
        tickVein(level, pos, state, random, false);
    }

    /** Extra heart-driven opportunities; only committed same-hive sources are eligible.
     * All actual mutations still go through the ordinary durable paid paths. */
    public static void boostPaidSource(ServerLevel level, BlockPos pos, java.util.UUID hive) {
        if (hive == null || !loaded(level, pos) || shocked(level, pos)
                || !hive.equals(com.carnis.mod.economy.VeinGrowthEconomy.owner(level, pos))) return;
        BlockState state = level.getBlockState(pos);
        if (state.is(ModBlocks.FLESH_VEINS.get())) tickVein(level, pos, state, level.random, true);
        else if (state.is(ModBlocks.LIVING_FLESH.get())) tickFlesh(level, pos, level.random);
    }

    private static void tickVein(ServerLevel level, BlockPos pos, BlockState state, RandomSource random, boolean boosted) {
        VeinTierEngine.drainCuts(level, pos);
        state = level.getBlockState(pos);
        if (!state.is(ModBlocks.FLESH_VEINS.get())) return;
        Anchor anchor = findAnchor(level, pos);
        if (anchor == Anchor.MISSING) {
            level.removeBlock(pos, false);
            return;
        }
        if (anchor != Anchor.FOUND || shocked(level, pos)) return;
        // 3.18.3: без живого сердца плоть спит — биомасса копится.
        if (!HiveNetwork.heartAlive(level)) return;
        // 2026-11-29: без близкого якоря Улья плоть спит — дальние заражённые
        // уголки не разносятся дальше, Улей развивает только ближнее кольцо.
        if (!nearHeart(level, pos)) return;
        // A paid or uncertain vein never spends the old dimension fund.
        if (!com.carnis.mod.economy.VeinGrowthEconomy.legacyVeinAllowed(level, pos)) {
            if (com.carnis.mod.economy.VeinGrowthEconomy.owner(level, pos) != null) {
                VeinTierEngine.retryAbsorption(level, pos);
                state = level.getBlockState(pos);
                if (com.carnis.mod.economy.VeinGrowthEconomy.owner(level, pos) != null) {
                    for (Direction direction : DIRECTIONS) if (MultifaceBlock.hasFace(state, direction)) {
                        BlockPos host = pos.relative(direction);
                        if (loaded(level, host)) observePaidHost(level, host, boosted);
                    }
                    if (com.carnis.mod.economy.VeinGrowthEconomy.owner(level, pos) != null) spread(level, pos, random);
                }
            }
            return;
        }
        VeinTierEngine.retryAbsorption(level, pos);
        state = level.getBlockState(pos);
        if (!state.is(ModBlocks.FLESH_VEINS.get())) return;
        for (Direction direction : DIRECTIONS) {
            if (MultifaceBlock.hasFace(state, direction)) {
                BlockPos host = pos.relative(direction);
                if (loaded(level, host)) observeHost(level, host);
            }
        }
        spread(level, pos, random);
    }

    /** Есть ли в сфере SPREAD_HEART_RADIUS вокруг точки живой якорь Улья (сердце или засеянное). */
    private static boolean nearHeart(ServerLevel level, BlockPos pos) {
        return HiveNetwork.get(level).anyWithin(HiveNetwork.Kind.HEART, pos, SPREAD_HEART_RADIUS);
    }

    /** Seeds veins from living flesh or veined soil under the same hive gates. */
    public static void tickFlesh(ServerLevel level, BlockPos pos, RandomSource random) {
        // 3.18.3: распространение — только при живом сердце; без него биомасса
        // накапливается, а не тратится (решение владельца).
        if (!shocked(level, pos) && HiveNetwork.heartAlive(level) && nearHeart(level, pos)) spread(level, pos, random);
    }

    /** All adjacent cells must be loaded; record every visible face, regardless of owner. */
    private static int paidCoverage(ServerLevel level, BlockPos host) {
        int faces = 0;
        for (Direction direction : DIRECTIONS) {
            BlockPos outside = host.relative(direction);
            if (!loaded(level, outside)) return -1;
            BlockState state = level.getBlockState(outside);
            if (state.is(ModBlocks.FLESH_VEINS.get()) && MultifaceBlock.hasFace(state, direction.getOpposite()))
                faces |= 1 << direction.ordinal();
        }
        return faces;
    }

    private static void observePaidHost(ServerLevel level, BlockPos hostPos, boolean boosted) {
        var map = PAID_TRACKED.computeIfAbsent(level.getServer(), ignored -> new LinkedHashMap<>());
        Key key = new Key(level.dimension(), hostPos.immutable());
        BlockState host = level.getBlockState(hostPos);
        var hive = com.carnis.mod.economy.TissueBufferEconomy.owner(level, hostPos);
        int faces = paidCoverage(level, hostPos);
        if (hive == null || faces <= 0 || Integer.bitCount(faces) != 1 || !InfestationMappings.isReinfectableBuffer(host) || shocked(level, hostPos)
                || !(level.getBlockEntity(hostPos) instanceof com.carnis.mod.block.entity.HiveStructureBlockEntity buffer)) {
            map.remove(key); return;
        }
        BlockPos source = null; Direction toHost = null;
        com.carnis.mod.block.entity.FleshVeinsBlockEntity vein = null;
        for (Direction direction : DIRECTIONS) {
            if ((faces & (1 << direction.ordinal())) == 0) continue;
            BlockPos candidate = hostPos.relative(direction);
            if (!com.carnis.mod.economy.ReinfectBufferEconomy.onlyFace(level.getBlockState(candidate), direction.getOpposite())
                    || !hive.equals(com.carnis.mod.economy.VeinGrowthEconomy.owner(level, candidate))
                    || !(level.getBlockEntity(candidate) instanceof com.carnis.mod.block.entity.FleshVeinsBlockEntity found)
                    || shocked(level, candidate) || !nearHeart(level, candidate) || findAnchor(level, candidate) != Anchor.FOUND) continue;
            source = candidate; toHost = direction.getOpposite(); vein = found; break;
        }
        if (source == null) { map.remove(key); return; }
        long now = level.getGameTime();
        PaidObservation old = map.get(key);
        if (old == null || !old.host().equals(host) || old.faces() != faces || !old.source().equals(source)
                || !old.sourceId().equals(vein.economicInstanceId()) || !old.bufferId().equals(buffer.economicInstanceId())
                || !old.hive().equals(hive) || now < old.since()) {
            if (old == null && map.size() >= MAX_TRACKED) map.remove(map.keySet().iterator().next());
            map.put(key, new PaidObservation(host, faces, source.immutable(), vein.economicInstanceId(), buffer.economicInstanceId(), hive, now));
            return;
        }
        if (now - old.since() < com.carnis.mod.economy.GrowthBoostPolicy.waitTicks(boosted)) return;
        BlockPos checkedSource = source; Direction checkedFace = toHost; int checkedFaces = faces;
        // Exposed soil accelerated by a heart becomes useful live substrate even when
        // combat adaptation would otherwise select ossified flesh. Natural random-tick
        // mapping, underground soil and other material families remain unchanged.
        BlockPos above = hostPos.above();
        boolean surfaceSoil = com.carnis.mod.economy.GrowthBoostPolicy.liveSurface(boosted,
                host.is(ModBlocks.VEINED_SOIL.get()), loaded(level, above),
                loaded(level, above) && level.isEmptyBlock(above), above.equals(source));
        BlockState replacement = surfaceSoil ? ModBlocks.LIVING_FLESH.get().defaultBlockState()
                : InfestationMappings.conversionTarget(CarnisWorldData.get(level), level.getRandom(), host);
        if (com.carnis.mod.economy.ReinfectBufferEconomy.convert(level, source, toHost, host, replacement,
                () -> loaded(level, hostPos) && (!surfaceSoil || loaded(level, above)
                        && (level.isEmptyBlock(above) || above.equals(checkedSource)))
                        && paidCoverage(level, hostPos) == checkedFaces
                        && !shocked(level, hostPos) && !shocked(level, checkedSource)
                        && HiveNetwork.heartAlive(level) && nearHeart(level, checkedSource)
                        && findAnchor(level, checkedSource) == Anchor.FOUND
                        && MultifaceBlock.hasFace(level.getBlockState(checkedSource), checkedFace))) {
            map.remove(key); ModMessages.sendToPlayersInLevel(level);
        }
    }

    private static void observeHost(ServerLevel level, BlockPos hostPos) {
        var map = TRACKED.computeIfAbsent(level.getServer(), ignored -> new LinkedHashMap<>());
        Key key = new Key(level.dimension(), hostPos.immutable());
        if (!com.carnis.mod.economy.TissueBufferEconomy.legacyMutationAllowed(level, hostPos)) { map.remove(key); return; }
        BlockState host = level.getBlockState(hostPos);
        int faces = 0;
        boolean complete = true;
        for (Direction direction : DIRECTIONS) {
            BlockPos outside = hostPos.relative(direction);
            if (!loaded(level, outside)) { complete = false; continue; }
            BlockState vein = level.getBlockState(outside);
            if (vein.is(ModBlocks.FLESH_VEINS.get()) && MultifaceBlock.hasFace(vein, direction.getOpposite())
                    && com.carnis.mod.economy.VeinGrowthEconomy.legacyVeinAllowed(level, outside))
                faces |= 1 << direction.ordinal();
        }
        // Только повторное заражение буферных блоков остаётся таймерным.
        // Обычные открытые блоки превращаются исключительно при переполнении t4.
        if (!complete || faces == 0 || !InfestationMappings.isReinfectableBuffer(host)
                || !eligibleHost(level, hostPos, host) || shocked(level, hostPos)) {
            map.remove(key);
            return;
        }
        long now = level.getGameTime();
        Observation old = map.get(key);
        if (old == null || !old.host().equals(host) || old.faces() != faces || now < old.since()) {
            if (old == null && map.size() >= MAX_TRACKED) map.remove(map.keySet().iterator().next());
            map.put(key, new Observation(host, faces, now));
            return;
        }
        if (now - old.since() < MUTATION_TICKS) return;
        CarnisWorldData data = CarnisWorldData.get(level);
        if (!data.tryConsumeBiomassPoints(BIOMASS_COST)) return;
        BlockState replacement = InfestationMappings.conversionTarget(data, level.getRandom(), host);
        if (level.setBlockAndUpdate(hostPos, replacement)) {
            map.remove(key);
            ModMessages.sendToPlayersInLevel(level);
        } else {
            data.addBiomassPoints(BIOMASS_COST);
        }
    }

    /**
     * Шанс выбора цели заражения (2026-12-01, правило владельца): 70% —
     * заражение блока, открытого снаружи (есть незастроенная грань — как на
     * поверхности), 30% — блока, закрытого со всех сторон (как под землёй).
     * Если в предпочтённой категории кандидатов нет, берём из другой — иначе
     * при отсутствии наземных соседей заражение замирало бы на 70% тиков.
     */
    private static final float SURFACE_CHANCE = 0.70F;

    private static void spread(ServerLevel level, BlockPos source, RandomSource random) {
        // Ownership comes from a committed physical source, never from nearby hearts.
        BlockState sourceState = level.getBlockState(source);
        boolean sourceIsVein = sourceState.is(ModBlocks.FLESH_VEINS.get());
        boolean legacy = sourceIsVein ? com.carnis.mod.economy.VeinGrowthEconomy.legacyVeinAllowed(level, source)
                : sourceState.is(ModBlocks.VEINED_SOIL.get()) ? com.carnis.mod.economy.TissueBufferEconomy.legacySoilAllowed(level, source)
                : com.carnis.mod.economy.SeedFleshEconomy.legacyFleshAllowed(level, source);
        boolean paid = !legacy;
        if (paid && com.carnis.mod.economy.VeinGrowthEconomy.owner(level, source) == null) return;
        int start = random.nextInt(6);
        java.util.List<BlockPos> surface = new java.util.ArrayList<>(6);
        java.util.List<BlockPos> buried = new java.util.ArrayList<>(6);
        for (int i = 0; i < 6; i++) {
            BlockPos hostPos = source.relative(DIRECTIONS[(start + i) % 6]);
            if (!loaded(level, hostPos) || shocked(level, hostPos)) continue;
            BlockState host = level.getBlockState(hostPos);
            if (!eligibleHost(level, hostPos, host)) continue;
            if (isFullyEnclosed(level, hostPos)) buried.add(hostPos); else surface.add(hostPos);
        }
        // A vein occupies the air cell next to its host. On a flat floor the
        // next floor block is diagonal to that cell, so the six direct neighbours
        // alone cannot continue the vein. Examine adjacent host blocks only for
        // additional *surface* candidates; buried candidates remain unchanged.
        if (sourceState.is(ModBlocks.FLESH_VEINS.get())) {
            java.util.Set<BlockPos> seen = new java.util.HashSet<>(surface);
            seen.addAll(buried);
            for (Direction attached : DIRECTIONS) {
                if (!MultifaceBlock.hasFace(sourceState, attached)) continue;
                BlockPos support = source.relative(attached);
                if (!loaded(level, support)) continue;
                for (int i = 0; i < 6; i++) {
                    BlockPos hostPos = support.relative(DIRECTIONS[(start + i) % 6]);
                    if (!seen.add(hostPos) || !loaded(level, hostPos) || shocked(level, hostPos)) continue;
                    BlockState host = level.getBlockState(hostPos);
                    if (eligibleHost(level, hostPos, host) && !isFullyEnclosed(level, hostPos)) surface.add(hostPos);
                }
            }
        }
        boolean preferSurface = random.nextFloat() < SURFACE_CHANCE;
        java.util.List<BlockPos> preferred = preferSurface ? surface : buried;
        java.util.List<BlockPos> fallback = preferSurface ? buried : surface;
        boolean sourceAnchored = findAnchor(level, source) == Anchor.FOUND;
        boolean growthAllowed = !sourceIsVein || VeinTierEngine.canGrow(level, source);
        for (BlockPos hostPos : preferred) if (tryHost(level, source, hostPos, random, sourceAnchored, sourceIsVein, growthAllowed, paid)) return;
        for (BlockPos hostPos : fallback) if (tryHost(level, source, hostPos, random, sourceAnchored, sourceIsVein, growthAllowed, paid)) return;
    }

    /** Попытка заразить одного кандидата: сначала жила, затем (для закрытого) прямой захват. */
    private static boolean tryHost(ServerLevel level, BlockPos source, BlockPos hostPos, RandomSource random,
                                   boolean sourceAnchored, boolean sourceIsVein, boolean growthAllowed, boolean paid) {
        BlockState host = level.getBlockState(hostPos);
        if (!eligibleHost(level, hostPos, host)) return false;
        if (!paid && !com.carnis.mod.economy.TissueBufferEconomy.legacyMutationAllowed(level, hostPos)) return false;
        if (tryPlaceVein(level, source, hostPos, host, random, sourceAnchored, sourceIsVein, growthAllowed, paid)) return true;
        // Paid buried-block conversion requires a distinct identity protocol for buffer blocks.
        if (paid) return false;
        // 3.18.3: если ни одна грань не годится для жилы (блок наглухо закрыт
        // соседями — под землёй, под листвой, в объёме каменного тела), он всё
        // равно заражается — напрямую, без жил, за ту же биомассу.
        int distance = Math.abs(hostPos.getX() - source.getX()) + Math.abs(hostPos.getY() - source.getY())
                + Math.abs(hostPos.getZ() - source.getZ());
        if (distance == 1 && isFullyEnclosed(level, hostPos)) return convertBuriedHost(level, hostPos, host);
        return false;
    }

    /**
     * Блок закрыт со всех шести сторон: каждая соседняя клетка загружена, не
     * подогнута, не огонь/портал/жидкость и занята невозращаемым блоком
     * (жила не в счёт — с ней работает движок жил).
     */
    private static boolean isFullyEnclosed(ServerLevel level, BlockPos hostPos) {
        for (Direction face : DIRECTIONS) {
            BlockPos outside = hostPos.relative(face);
            if (!loaded(level, outside) || shocked(level, outside)) return false;
            BlockState existing = level.getBlockState(outside);
            if (forbidden(existing)) return false;
            if (existing.isAir() || existing.canBeReplaced() || existing.is(ModBlocks.FLESH_VEINS.get())) {
                return false;
            }
        }
        return true;
    }

    /** Постановка жилы на грань хозяина; true — жила поставлена или утолщена. */
    private static boolean tryPlaceVein(ServerLevel level, BlockPos source, BlockPos hostPos, BlockState host,
                                        RandomSource random, boolean sourceAnchored, boolean sourceIsVein, boolean growthAllowed, boolean paid) {
        int first = random.nextInt(6);
        for (int j = 0; j < 6; j++) {
            Direction face = DIRECTIONS[(first + j) % 6];
            BlockPos outside = hostPos.relative(face);
            if (!loaded(level, outside) || shocked(level, outside)) continue;
            if (sourceIsVein && (Math.abs(outside.getX() - source.getX()) > 1
                    || Math.abs(outside.getY() - source.getY()) > 1
                    || Math.abs(outside.getZ() - source.getZ()) > 1)) continue;
            // A newly placed child has no lineage yet; a verified parent can anchor it.
            if (!sourceAnchored && findAnchor(level, outside) != Anchor.FOUND) continue;
            BlockState existing = level.getBlockState(outside);
            if (forbidden(existing)) continue;
            boolean vein = existing.is(ModBlocks.FLESH_VEINS.get());
            // Never add paid faces to a foreign/unbound vein or replace flora.
            if (paid && (vein || !existing.isAir())) continue;
            if (!paid && (!com.carnis.mod.economy.TissueBufferEconomy.legacyMutationAllowed(level, outside)
                    || vein && !com.carnis.mod.economy.VeinGrowthEconomy.legacyVeinAllowed(level, outside))) continue;
            if (!vein && !growthAllowed) continue;
            if (!vein && !existing.isAir() && (existing.isSolidRender(level, outside) || !existing.canBeReplaced())) continue;
            BlockState placementBase = vein ? existing : Blocks.AIR.defaultBlockState();
            BlockState result = ModBlocks.FLESH_VEINS.get().getStateForPlacement(
                    placementBase, level, outside, face.getOpposite());
            if (result == null || result.equals(existing)) continue;
            if (paid) {
                Direction attachedFace = face.getOpposite();
                if (com.carnis.mod.economy.VeinGrowthEconomy.grow(level, source, outside, attachedFace, result,
                        () -> loaded(level, hostPos) && loaded(level, outside) && !shocked(level, source)
                                && !shocked(level, hostPos) && !shocked(level, outside)
                                && host.equals(level.getBlockState(hostPos)) && eligibleHost(level, hostPos, host)
                                && (findAnchor(level, source) == Anchor.FOUND || findAnchor(level, outside) == Anchor.FOUND)
                                && (!sourceIsVein || VeinTierEngine.canGrow(level, source)) && result.canSurvive(level, outside))) {
                    level.playSound(null, outside, ModSounds.HIVE_SPREAD.get(), SoundSource.BLOCKS, 0.65F, 1.0F);
                    return true;
                }
                continue;
            }
            if (level.setBlockAndUpdate(outside, result)) {
                // Placement can synchronously cause neighbour updates. Do not let a
                // new growth overtake a cut or a newly unavailable ancestor.
                if (!vein && !VeinTierEngine.canGrow(level, source)) {
                    level.setBlockAndUpdate(outside, existing);
                    return false;
                }
                level.playSound(null, outside, ModSounds.HIVE_SPREAD.get(),
                        SoundSource.BLOCKS, 0.65F, 1.0F);
                // A new cell sends one growth impulse through its recorded lineage.
                // A new face on an existing vein does not create a child.
                if (!vein) VeinTierEngine.onChildGrown(level, source, outside);
                return true;
            }
        }
        return false;
    }

    /**
     * Прямое заражение хозяина плотью извне (2026-11-29, заражённая слизь).
     *
     * <p>Те же правила, что у обычной конверсии: блок без блок-сущности,
     * твёрдость 0..5, кроме защищённых блоков Улья (три буфера допускаются),
     * вне огня/порталов/жидкостей; списывает
     * {@value #BIOMASS_COST} биомассы. В отличие от {@link #convertBuriedHost}
     * грани открытыми быть могут — это и есть «просачивание» слизи в грунт,
     * а не застрявшая жила.
     *
     * @return true — блок обращён в плоть (или окаменелую плоть при высоком
     *         уровне огненной адаптации)
     */
    public static boolean infectHost(ServerLevel level, BlockPos hostPos, BlockState host) {
        if (!loaded(level, hostPos) || shocked(level, hostPos)
                || !com.carnis.mod.economy.TissueBufferEconomy.legacyMutationAllowed(level, hostPos)) return false;
        if (!eligibleHost(level, hostPos, host)) return false;
        CarnisWorldData data = CarnisWorldData.get(level);
        if (!data.tryConsumeBiomassPoints(BIOMASS_COST)) return false;
        BlockState replacement = InfestationMappings.conversionTarget(data, level.getRandom(), host);
        if (level.setBlockAndUpdate(hostPos, replacement)) {
            HiveNetwork.observe(level, hostPos, replacement, true);
            com.carnis.mod.network.ModMessages.sendToPlayersInLevel(level);
            return true;
        }
        data.addBiomassPoints(BIOMASS_COST);
        return false;
    }

    /**
     * Прямая конверсия замурованного блока в плоть (3.18.3).
     *
     * <p>Применима только если НИ ОДНА грань хозяина не пригодна для жилы:
     * клетки на всех шести сторонах заняты невоздушными, незаменяемыми,
     * нежильными блоками (или чанки не загружены / чанки подогнуты / рядом
     * огонь и лава) — тогда отказ. Если хоть одна грань открыта, решает
     * движок жил, и прямая конверсия не применяется. Биомасса списывается
     * так же, как за мутацию хозяина, — иначе закрытые блоки были бы
     * бесплатным каналом заражения.
     */
    private static boolean convertBuriedHost(ServerLevel level, BlockPos hostPos, BlockState host) {
        if (!isFullyEnclosed(level, hostPos)
                || !com.carnis.mod.economy.TissueBufferEconomy.legacyMutationAllowed(level, hostPos)) return false;
        CarnisWorldData data = CarnisWorldData.get(level);
        if (!data.tryConsumeBiomassPoints(BIOMASS_COST)) return false;
        BlockState replacement = InfestationMappings.conversionTarget(data, level.getRandom(), host);
        if (level.setBlockAndUpdate(hostPos, replacement)) {
            // Тихо заражаем; модель дометок — transition block entity — рисует
            // переход сама, отдельной анимации не нужно.
            HiveNetwork.observe(level, hostPos, replacement, true);
            ModMessages.sendToPlayersInLevel(level);
            return true;
        }
        data.addBiomassPoints(BIOMASS_COST);
        return false;
    }

    /**
     * Импульс при появлении сердца (3.18.3): до {@value #HEART_BEAT_BURST}
     * ближайших очагов живой плоти получают попытку роста немедленно —
     * «сердце бьётся, плоть распространяется». Оплата биомассой — как при
     * обычном тике роста.
     */
    public static void heartBeatBurst(ServerLevel level, BlockPos heartPos) {
        java.util.List<BlockPos> flesh = HiveNetwork.get(level).positions(HiveNetwork.Kind.INFECTION, heartPos, 24);
        flesh.addAll(HiveNetwork.get(level).positions(HiveNetwork.Kind.VEIN_SOIL_ANCHOR, heartPos, 24));
        if (flesh.isEmpty()) return;
        // 2026-11-29: в первую очередь — ближайшие к сердцу очаги, а не случайные.
        flesh.sort(java.util.Comparator.comparingDouble(p -> p.distSqr(heartPos)));
        int limit = Math.min(HEART_BEAT_BURST, flesh.size());
        for (int burst = 0; burst < limit; burst++) {
            BlockPos source = flesh.get(burst);
            if (!loaded(level, source)) continue;
            BlockState state = level.getBlockState(source);
            if (!InfectionTickQueue.isInfectionSource(state) && !state.is(ModBlocks.VEINED_SOIL.get())) continue;
            spread(level, source, level.random);
        }
    }

    static boolean eligibleHost(ServerLevel level, BlockPos pos, BlockState state) {
        float hardness = state.getDestroySpeed(level, pos);
        // Три буферных блока — исключение из защиты блоков Улья: они
        // заражаются повторно. Терминальные древесина и крона защищены.
        boolean reinfectable = InfestationMappings.isReinfectableBuffer(state);
        return !forbidden(state) && !state.isAir() && !state.hasBlockEntity()
                && (!state.is(ModBlockTags.HIVE_BLOCKS) || reinfectable)
                && !InfestationMappings.isTerminalBuffer(state)
                && !InfectionTickQueue.isInfectionSource(state) && state.isSolidRender(level, pos)
                && hardness >= 0.0F && hardness <= 5.0F;
    }

    private static boolean forbidden(BlockState state) {
        return state.is(BlockTags.FIRE) || state.is(BlockTags.PORTALS)
                || state.getBlock() instanceof LiquidBlock || !state.getFluidState().isEmpty();
    }

    static boolean loaded(ServerLevel level, BlockPos pos) {
        return !level.isOutsideBuildHeight(pos) && level.hasChunkAt(pos);
    }

    static boolean shocked(ServerLevel level, BlockPos pos) {
        return CarnisWorldData.get(level).isChunkShocked(new ChunkPos(pos), level.getGameTime());
    }

    static int localAnchor(ServerLevel level, BlockPos center) {
        return HiveNetwork.get(level).liveFleshAnchor(level, center, ANCHOR_RADIUS);
    }

    private static Anchor findAnchor(ServerLevel level, BlockPos center) {
        int local = localAnchor(level, center);
        if (local == 1) return Anchor.FOUND;
        int linked = VeinTierEngine.lineageAnchor(level, center);
        if (linked == 1) return Anchor.FOUND;
        return local == -1 || linked == -1 ? Anchor.UNKNOWN : Anchor.MISSING;
    }
}
