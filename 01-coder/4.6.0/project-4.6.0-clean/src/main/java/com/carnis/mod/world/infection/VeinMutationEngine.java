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
import net.minecraft.world.level.block.Block;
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
    private enum Anchor { FOUND, MISSING, UNKNOWN }

    public static void tickVein(ServerLevel level, BlockPos pos, BlockState state, RandomSource random) {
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

    /** Called by a flesh block's random tick to seed veins on neighboring hosts. */
    public static void tickFlesh(ServerLevel level, BlockPos pos, RandomSource random) {
        // 3.18.3: распространение — только при живом сердце; без него биомасса
        // накапливается, а не тратится (решение владельца).
        if (!shocked(level, pos) && HiveNetwork.heartAlive(level) && nearHeart(level, pos)) spread(level, pos, random);
    }

    private static void observeHost(ServerLevel level, BlockPos hostPos) {
        var map = TRACKED.computeIfAbsent(level.getServer(), ignored -> new LinkedHashMap<>());
        Key key = new Key(level.dimension(), hostPos.immutable());
        BlockState host = level.getBlockState(hostPos);
        int faces = 0;
        boolean complete = true;
        for (Direction direction : DIRECTIONS) {
            BlockPos outside = hostPos.relative(direction);
            if (!loaded(level, outside)) { complete = false; continue; }
            BlockState vein = level.getBlockState(outside);
            if (vein.is(ModBlocks.FLESH_VEINS.get()) && MultifaceBlock.hasFace(vein, direction.getOpposite()))
                faces |= 1 << direction.ordinal();
        }
        if (!complete || faces == 0 || !eligibleHost(level, hostPos, host) || shocked(level, hostPos)) {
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
        BlockState replacement = conversionTarget(data, level.getRandom(), host);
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
        boolean preferSurface = random.nextFloat() < SURFACE_CHANCE;
        java.util.List<BlockPos> preferred = preferSurface ? surface : buried;
        java.util.List<BlockPos> fallback = preferSurface ? buried : surface;
        for (BlockPos hostPos : preferred) if (tryHost(level, source, hostPos, random)) return;
        for (BlockPos hostPos : fallback) if (tryHost(level, source, hostPos, random)) return;
    }

    /** Попытка заразить одного кандидата: сначала жила, затем (для закрытого) прямой захват. */
    private static boolean tryHost(ServerLevel level, BlockPos source, BlockPos hostPos, RandomSource random) {
        BlockState host = level.getBlockState(hostPos);
        if (!eligibleHost(level, hostPos, host)) return false;
        if (tryPlaceVein(level, source, hostPos, host, random)) return true;
        // 3.18.3: если ни одна грань не годится для жилы (блок наглухо закрыт
        // соседями — под землёй, под листвой, в объёме каменного тела), он всё
        // равно заражается — напрямую, без жил, за ту же биомассу.
        if (isFullyEnclosed(level, hostPos)) return convertBuriedHost(level, hostPos, host);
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
    private static boolean tryPlaceVein(ServerLevel level, BlockPos source, BlockPos hostPos, BlockState host, RandomSource random) {
        int first = random.nextInt(6);
        for (int j = 0; j < 6; j++) {
            Direction face = DIRECTIONS[(first + j) % 6];
            BlockPos outside = hostPos.relative(face);
            if (!loaded(level, outside) || shocked(level, outside) || findAnchor(level, outside) != Anchor.FOUND) continue;
            BlockState existing = level.getBlockState(outside);
            if (forbidden(existing)) continue;
            boolean vein = existing.is(ModBlocks.FLESH_VEINS.get());
            if (!vein && !existing.isAir() && (existing.isSolidRender(level, outside) || !existing.canBeReplaced())) continue;
            BlockState placementBase = vein ? existing : Blocks.AIR.defaultBlockState();
            BlockState result = ModBlocks.FLESH_VEINS.get().getStateForPlacement(
                    placementBase, level, outside, face.getOpposite());
            if (result != null && !result.equals(existing) && level.setBlockAndUpdate(outside, result)) {
                level.playSound(null, outside, ModSounds.HIVE_SPREAD.get(),
                        SoundSource.BLOCKS, 0.65F, 1.0F);
                // Новый росток давит на цепь: родитель и его предки
                // утолщаются, на t4 жила поглощает свою клетку.
                //
                // ⚠️ Два условия здесь не косметические (обе ошибки
                // были в первой версии):
                //  * `!vein` — рост цепи это НОВАЯ жила на новой клетке.
                //    Добавление грани к уже стоящей жиле цепь не удлиняет,
                //    и поднимать тиры от него нельзя;
                //  * родитель — `source`, а не `outside`. `outside` и есть
                //    только что поставленный росток (t1); если начать
                //    импульс с него, утолщался бы он сам, а не цепь.
                if (!vein) VeinTierEngine.onChildGrown(level, source);
                return true;
            }
        }
        return false;
    }

    /**
     * Прямое заражение хозяина плотью извне (2026-11-29, заражённая слизь).
     *
     * <p>Те же правила, что у обычной конверсии: блок без блок-сущности,
     * твёрдость 0..5, не блоки Улья, вне огня/порталов/жидкостей; списывает
     * {@value #BIOMASS_COST} биомассы. В отличие от {@link #convertBuriedHost}
     * грани открытыми быть могут — это и есть «просачивание» слизи в грунт,
     * а не застрявшая жила.
     *
     * @return true — блок обращён в плоть (или окаменелую плоть при высоком
     *         уровне огненной адаптации)
     */
    public static boolean infectHost(ServerLevel level, BlockPos hostPos, BlockState host) {
        if (!loaded(level, hostPos) || shocked(level, hostPos)) return false;
        if (!eligibleHost(level, hostPos, host)) return false;
        CarnisWorldData data = CarnisWorldData.get(level);
        if (!data.tryConsumeBiomassPoints(BIOMASS_COST)) return false;
        BlockState replacement = conversionTarget(data, level.getRandom(), host);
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
        if (!isFullyEnclosed(level, hostPos)) return false;
        CarnisWorldData data = CarnisWorldData.get(level);
        if (!data.tryConsumeBiomassPoints(BIOMASS_COST)) return false;
        BlockState replacement = conversionTarget(data, level.getRandom(), host);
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
        if (flesh.isEmpty()) return;
        // 2026-11-29: в первую очередь — ближайшие к сердцу очаги, а не случайные.
        flesh.sort(java.util.Comparator.comparingDouble(p -> p.distSqr(heartPos)));
        int limit = Math.min(HEART_BEAT_BURST, flesh.size());
        for (int burst = 0; burst < limit; burst++) {
            BlockPos source = flesh.get(burst);
            if (!loaded(level, source)) continue;
            BlockState state = level.getBlockState(source);
            if (!InfectionTickQueue.isInfectionSource(state)) continue;
            spread(level, source, level.random);
        }
    }

    private static boolean eligibleHost(ServerLevel level, BlockPos pos, BlockState state) {
        float hardness = state.getDestroySpeed(level, pos);
        // Жилы не заражают блоки улья (решение заказчика 2026-11-29):
        // жилы не должны «поедать» собственные органы, мембрану, шипы,
        // панцирь купола и прочую carnis-оснастку — только внешние блоки.
        // Тег hive_blocks покрывает все блоки мода; плоть и жилы уже
        // отсекаются isInfectionSource ниже.
        // 2026-12-01, правила владельца: некротическая древесина и споровая
        // крона не заражаются заново; остальные три блока Буферной зоны
        // указывают семейством сами на себя (см. InfestationMappings.selfMapping).
        return !forbidden(state) && !state.isAir() && !state.hasBlockEntity()
                && !state.is(ModBlockTags.HIVE_BLOCKS)
                && !InfestationMappings.selfMapping(state)
                && !InfectionTickQueue.isInfectionSource(state) && state.isSolidRender(level, pos)
                && hardness >= 0.0F && hardness <= 5.0F;
    }

    private static boolean forbidden(BlockState state) {
        return state.is(BlockTags.FIRE) || state.is(BlockTags.PORTALS)
                || state.getBlock() instanceof LiquidBlock || !state.getFluidState().isEmpty();
    }

    /** Плоть по огненной адаптации (как во всех трёх прежних местах конверсии). */
    private static BlockState fleshFor(CarnisWorldData data) {
        return data.getFireAdaptation() >= 300L
                ? ModBlocks.OSSIFIED_FLESH.get().defaultBlockState()
                : ModBlocks.LIVING_FLESH.get().defaultBlockState();
    }

    /**
     * Цель заражения блока по правилам владельца (2026-12-01): семейство блока
     * определяет результат, с редким шансом (5%) заражение перерождается:
     *  — в «Оскверненную Землю»: плоть по адаптации;
     *  — в «Окаменевшую Породу»: «Пористый Костяной Блок» либо плоть по
     *    адаптации (50/50);
     *  — в «Пористый Костяной Блок»: окремнелая плоть.
     * Незнакомые семейства превращаются в плоть по адаптации (прежнее поведение).
     */
    private static BlockState conversionTarget(CarnisWorldData data, RandomSource random, BlockState host) {
        InfestationMappings.Family family = InfestationMappings.familyOf(host);
        Block mapped = InfestationMappings.blockOf(family);
        if (mapped == null) return fleshFor(data);
        switch (family) {
            case DIRT:
                if (random.nextFloat() < InfestationMappings.RARE_FLESH_CHANCE) return fleshFor(data);
                break;
            case STONE:
                if (random.nextFloat() < InfestationMappings.RARE_FLESH_CHANCE) {
                    return random.nextBoolean()
                            ? ModBlocks.POROUS_BONE_BLOCK.get().defaultBlockState()
                            : fleshFor(data);
                }
                break;
            case BONE:
                if (random.nextFloat() < InfestationMappings.RARE_FLESH_CHANCE) {
                    return ModBlocks.OSSIFIED_FLESH.get().defaultBlockState();
                }
                break;
            default:
                break;
        }
        return mapped.defaultBlockState();
    }

    private static boolean loaded(ServerLevel level, BlockPos pos) {
        return !level.isOutsideBuildHeight(pos) && level.hasChunkAt(pos);
    }

    private static boolean shocked(ServerLevel level, BlockPos pos) {
        return CarnisWorldData.get(level).isChunkShocked(new ChunkPos(pos), level.getGameTime());
    }

    private static Anchor findAnchor(ServerLevel level, BlockPos center) {
        // 2026-11-29: якорь ищем по индексу Улья — ромб 4³ из getBlockState
        // вызывал сотни проверок на каждый randomTick жилы и на каждую грань роста.
        return switch (HiveNetwork.get(level).liveFleshAnchor(level, center, ANCHOR_RADIUS)) {
            case 1 -> Anchor.FOUND;
            case -1 -> Anchor.UNKNOWN;
            default -> Anchor.MISSING;
        };
    }
}
