package com.carnis.mod.world.infection;

import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.init.ModSounds;
import com.carnis.mod.network.ModMessages;
import com.carnis.mod.world.CarnisWorldData;
import com.carnis.mod.init.ModBlockTags;
import com.carnis.mod.world.HiveNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.sounds.SoundSource;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.MultifaceBlock;
import net.minecraft.world.level.block.state.BlockState;


/**
 * Bounded, random-tick-driven vein growth and immediately attempted buffer mutation.
 *
 * <p>Тиры жил ведёт {@link VeinTierEngine}: здесь только точки роста и
 * отсечения. Разделение важно — этот класс про «где появится жила», а тир
 * про «насколько она налилась».
 */
public final class VeinMutationEngine {
    private static final int ANCHOR_RADIUS = 4;
    private static final long BIOMASS_COST = 5L;
    /**
     * Дальность действия Улья: в этой сфере вокруг Сердца/Нексуса плоть растит
     * жилы и поглощает блоки. Дальше — «дальние уголки» заражения бездействуют
     * (2026-11-29): Улей развивает прежде всего область вокруг якоря.
     */
    private static final int SPREAD_HEART_RADIUS = 64;
    private static final Direction[] DIRECTIONS = Direction.values();

    private VeinMutationEngine() { }

    private enum Anchor { FOUND, MISSING, UNKNOWN }

    public static void tickVein(ServerLevel level, BlockPos pos, BlockState state, RandomSource random) {
        tickVein(level, pos, state, random, false, null);
    }

    /** Extra heart-driven opportunities; only committed same-hive sources are eligible.
     * All actual mutations still go through the ordinary durable paid paths. */
    public static void boostPaidSource(ServerLevel level, BlockPos pos, java.util.UUID hive, BlockPos heartPos) {
        if (hive == null || heartPos == null || !loaded(level, pos) || shocked(level, pos)
                || !hive.equals(com.carnis.mod.economy.VeinGrowthEconomy.owner(level, pos))) return;
        BlockState state = level.getBlockState(pos);
        if (state.is(ModBlocks.FLESH_VEINS.get())) tickVein(level, pos, state, level.random, true, heartPos);
        else if (state.is(ModBlocks.LIVING_FLESH.get()) || state.is(ModBlocks.VEINED_SOIL.get())) tickFlesh(level, pos, level.random, heartPos);
    }

    private static void tickVein(ServerLevel level, BlockPos pos, BlockState state, RandomSource random, boolean boosted, BlockPos priorityCenter) {
        VeinTierEngine.drainCuts(level, pos);
        state = level.getBlockState(pos);
        if (!state.is(ModBlocks.FLESH_VEINS.get())) return;
        Anchor anchor = findAnchor(level, pos);
        if (anchor == Anchor.MISSING) {
            level.removeBlock(pos, false);
            return;
        }
        if (anchor != Anchor.FOUND || shocked(level, pos)) return;
        // Growth is gated on a nearby confirmed same-hive heart.
        if (!activeSource(level, pos)) return;
        // A paid or uncertain vein never spends the old dimension fund.
        if (!com.carnis.mod.economy.VeinGrowthEconomy.legacyVeinAllowed(level, pos)) {
            if (com.carnis.mod.economy.VeinGrowthEconomy.owner(level, pos) != null) {
                if (!VeinGeometryWorld.update(level, pos)) return;
                VeinTierEngine.retryAbsorption(level, pos);
                state = level.getBlockState(pos);
                if (com.carnis.mod.economy.VeinGrowthEconomy.owner(level, pos) != null) {
                    for (Direction direction : DIRECTIONS) if (MultifaceBlock.hasFace(state, direction)) {
                        BlockPos host = pos.relative(direction);
                        if (loaded(level, host)) observePaidHost(level, host, boosted);
                    }
                    if (com.carnis.mod.economy.VeinGrowthEconomy.owner(level, pos) != null) spread(level, pos, random, priorityCenter);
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
        spread(level, pos, random, null);
    }

    /** Paid growth requires a physically confirmed heart of the same hive nearby. */
    private static boolean activeHive(ServerLevel level, BlockPos pos, java.util.UUID hive) {
        if (hive == null) return HiveNetwork.heartAlive(level) && nearHeart(level, pos);
        try {
            var data = com.carnis.mod.economy.HiveEconomyStore.attachExisting(level);
            var focus = data.starterForHive(hive);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive)
                    || focus != null && focus.stage() != com.carnis.mod.economy.HiveStarterJournal.Stage.MATURE) return false;
            for (BlockPos heart : HiveNetwork.get(level).positions(HiveNetwork.Kind.HEART, pos, SPREAD_HEART_RADIUS)) {
                var binding = data.block(heart.asLong());
                if (binding != null && hive.equals(binding.hive())
                        && com.carnis.mod.economy.HiveGameDiagnostics.heart(level, heart, data).status()
                        == com.carnis.mod.economy.HiveGameDiagnostics.Status.MATCH) return true;
            }
            return false;
        } catch (java.io.IOException | IllegalStateException failure) { return false; }
    }
    private static boolean activeSource(ServerLevel level, BlockPos pos) {
        return activeHive(level, pos, com.carnis.mod.economy.VeinGrowthEconomy.owner(level, pos));
    }

    /** Есть ли в сфере SPREAD_HEART_RADIUS вокруг точки живой якорь Улья (сердце или засеянное). */
    private static boolean nearHeart(ServerLevel level, BlockPos pos) {
        return HiveNetwork.get(level).anyWithin(HiveNetwork.Kind.HEART, pos, SPREAD_HEART_RADIUS);
    }

    /** Seeds veins from living flesh or veined soil under the same hive gates. */
    public static void tickFlesh(ServerLevel level, BlockPos pos, RandomSource random) {
        tickFlesh(level, pos, random, null);
    }

    private static void tickFlesh(ServerLevel level, BlockPos pos, RandomSource random, BlockPos priorityCenter) {
        // Natural foci remain dormant until their own heart matures.
        if (!shocked(level, pos) && activeSource(level, pos)) spread(level, pos, random, priorityCenter);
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

    /** Called after an absorption receipt is committed, and also retried on later vein ticks. */
    public static void observeCreatedBuffer(ServerLevel level, BlockPos hostPos, BlockPos source, boolean paid) {
        if (!loaded(level, hostPos) || !loaded(level, source) || shocked(level, hostPos) || shocked(level, source)
                || !activeSource(level, source) || findAnchor(level, source) != Anchor.FOUND) return;
        if (paid) observePaidHost(level, hostPos, true); else observeHost(level, hostPos);
    }

    private static void observePaidHost(ServerLevel level, BlockPos hostPos, boolean boosted) {
        BlockState host = level.getBlockState(hostPos);
        var hive = com.carnis.mod.economy.TissueBufferEconomy.owner(level, hostPos);
        int faces = paidCoverage(level, hostPos);
        if (hive == null || faces <= 0 || Integer.bitCount(faces) != 1 || !InfestationMappings.isReinfectableBuffer(host) || shocked(level, hostPos)
                || !(level.getBlockEntity(hostPos) instanceof com.carnis.mod.block.entity.HiveStructureBlockEntity)) {
            return;
        }
        BlockPos source = null; Direction toHost = null;
        for (Direction direction : DIRECTIONS) {
            if ((faces & (1 << direction.ordinal())) == 0) continue;
            BlockPos candidate = hostPos.relative(direction);
            if (com.carnis.mod.block.FleshVeinsBlock.tierOf(level.getBlockState(candidate)) != com.carnis.mod.block.FleshVeinsBlock.MAX_TIER
                    || !com.carnis.mod.economy.ReinfectBufferEconomy.onlyFace(level.getBlockState(candidate), direction.getOpposite())
                    || !hive.equals(com.carnis.mod.economy.VeinGrowthEconomy.owner(level, candidate))
                    || !(level.getBlockEntity(candidate) instanceof com.carnis.mod.block.entity.FleshVeinsBlockEntity)
                    || shocked(level, candidate) || !activeHive(level, candidate, hive) || findAnchor(level, candidate) != Anchor.FOUND) continue;
            source = candidate; toHost = direction.getOpposite(); break;
        }
        if (source == null) return;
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
                        && activeHive(level, checkedSource, hive)
                        && findAnchor(level, checkedSource) == Anchor.FOUND
                        && MultifaceBlock.hasFace(level.getBlockState(checkedSource), checkedFace))) {
            ModMessages.sendToPlayersInLevel(level);
        }
    }

    private static void observeHost(ServerLevel level, BlockPos hostPos) {
        if (!com.carnis.mod.economy.TissueBufferEconomy.legacyBufferAllowed(level, hostPos)) return;
        BlockState host = level.getBlockState(hostPos);
        int faces = 0;
        boolean complete = true;
        for (Direction direction : DIRECTIONS) {
            BlockPos outside = hostPos.relative(direction);
            if (!loaded(level, outside)) { complete = false; continue; }
            BlockState vein = level.getBlockState(outside);
            if (vein.is(ModBlocks.FLESH_VEINS.get()) && com.carnis.mod.block.FleshVeinsBlock.tierOf(vein) == com.carnis.mod.block.FleshVeinsBlock.MAX_TIER
                    && MultifaceBlock.hasFace(vein, direction.getOpposite())
                    && com.carnis.mod.economy.VeinGrowthEconomy.legacyVeinAllowed(level, outside))
                faces |= 1 << direction.ordinal();
        }
        // Reinfect suitable buffers on the current opportunity, without a separate timer.
        // Обычные открытые блоки превращаются исключительно при переполнении t4.
        if (!complete || faces == 0 || !InfestationMappings.isReinfectableBuffer(host)
                || forbidden(host) || !host.isSolidRender(level, hostPos)
                || host.getDestroySpeed(level, hostPos) < 0.0F || host.getDestroySpeed(level, hostPos) > 5.0F
                || shocked(level, hostPos)) {
            return;
        }
        CarnisWorldData data = CarnisWorldData.get(level);
        if (!data.tryConsumeBiomassPoints(BIOMASS_COST)) return;
        BlockState replacement = InfestationMappings.conversionTarget(data, level.getRandom(), host);
        if (level.setBlockAndUpdate(hostPos, replacement)) {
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

    private static boolean eligibleVeinSupport(ServerLevel level, BlockPos pos, BlockState state, java.util.UUID hive) {
        if (eligibleHost(level, pos, state)) return true;
        if (hive == null || !InfestationMappings.isReinfectableBuffer(state) || shocked(level, pos)) return false;
        // Reinfection requires exactly one attached vein; avoid creating a permanent
        // multi-face blockade on already registered buffers, and don't force chunks.
        return paidCoverage(level, pos) == 0 && hive.equals(com.carnis.mod.economy.TissueBufferEconomy.owner(level, pos));
    }

    private static void spread(ServerLevel level, BlockPos source, RandomSource random, BlockPos priorityCenter) {
        // Ownership comes from a committed physical source, never from nearby hearts.
        BlockState sourceState = level.getBlockState(source);
        boolean sourceIsVein = sourceState.is(ModBlocks.FLESH_VEINS.get());
        boolean legacy = sourceIsVein ? com.carnis.mod.economy.VeinGrowthEconomy.legacyVeinAllowed(level, source)
                : sourceState.is(ModBlocks.VEINED_SOIL.get()) ? com.carnis.mod.economy.TissueBufferEconomy.legacySoilAllowed(level, source)
                : com.carnis.mod.economy.SeedFleshEconomy.legacyFleshAllowed(level, source);
        boolean paid = !legacy;
        java.util.UUID sourceHive = paid ? com.carnis.mod.economy.VeinGrowthEconomy.owner(level, source) : null;
        if (paid && sourceHive == null) return;
        int start = random.nextInt(6);
        java.util.List<BlockPos> surface = new java.util.ArrayList<>(6);
        java.util.List<BlockPos> buried = new java.util.ArrayList<>(6);
        for (int i = 0; i < 6; i++) {
            BlockPos hostPos = source.relative(DIRECTIONS[(start + i) % 6]);
            if (!loaded(level, hostPos) || shocked(level, hostPos)) continue;
            BlockState host = level.getBlockState(hostPos);
            if (!eligibleVeinSupport(level, hostPos, host, sourceHive)) continue;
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
                    if (eligibleVeinSupport(level, hostPos, host, sourceHive) && !isFullyEnclosed(level, hostPos)) surface.add(hostPos);
                }
            }
        }
        // Heart boosts prefer nearer candidates within each existing category.
        // Stable sorting preserves the randomized order at equal distances. The
        // normal random-tick path passes null and retains its original behavior.
        if (paid && priorityCenter != null) {
            var nearest = java.util.Comparator.comparingDouble((BlockPos p) -> p.distSqr(priorityCenter));
            surface.sort(nearest);
            buried.sort(nearest);
        }
        boolean preferSurface = random.nextFloat() < SURFACE_CHANCE;
        java.util.List<BlockPos> preferred = preferSurface ? surface : buried;
        java.util.List<BlockPos> fallback = preferSurface ? buried : surface;
        boolean sourceAnchored = findAnchor(level, source) == Anchor.FOUND;
        boolean growthAllowed = !sourceIsVein || VeinTierEngine.canGrow(level, source);
        // Repair already-owned convertible gaps before spending a limited branch on
        // a new frontier. Still requires a real same-hive source, a new vein and T4;
        // no direct rewrite, foreign takeover or extra branch allowance is implied.
        if (paid) {
            for (BlockPos hostPos : preferred) if (InfestationMappings.isReinfectableBuffer(level.getBlockState(hostPos))
                    && tryHost(level, source, hostPos, random, sourceAnchored, sourceIsVein, growthAllowed, true, sourceHive)) return;
            for (BlockPos hostPos : fallback) if (InfestationMappings.isReinfectableBuffer(level.getBlockState(hostPos))
                    && tryHost(level, source, hostPos, random, sourceAnchored, sourceIsVein, growthAllowed, true, sourceHive)) return;
        }
        for (BlockPos hostPos : preferred) if ((!paid || !InfestationMappings.isReinfectableBuffer(level.getBlockState(hostPos)))
                && tryHost(level, source, hostPos, random, sourceAnchored, sourceIsVein, growthAllowed, paid, sourceHive)) return;
        for (BlockPos hostPos : fallback) if ((!paid || !InfestationMappings.isReinfectableBuffer(level.getBlockState(hostPos)))
                && tryHost(level, source, hostPos, random, sourceAnchored, sourceIsVein, growthAllowed, paid, sourceHive)) return;
    }

    /** Попытка заразить одного кандидата: сначала жила, затем (для закрытого) прямой захват. */
    private static boolean tryHost(ServerLevel level, BlockPos source, BlockPos hostPos, RandomSource random,
                                   boolean sourceAnchored, boolean sourceIsVein, boolean growthAllowed, boolean paid, java.util.UUID sourceHive) {
        BlockState host = level.getBlockState(hostPos);
        if (!eligibleVeinSupport(level, hostPos, host, sourceHive)) return false;
        if (!paid && !com.carnis.mod.economy.TissueBufferEconomy.legacyMutationAllowed(level, hostPos)) return false;
        if (tryPlaceVein(level, source, hostPos, host, random, sourceAnchored, sourceIsVein, growthAllowed, paid, sourceHive)) return true;
        // Paid buried-block conversion requires a distinct identity protocol for buffer blocks.
        if (paid) return false;
        // 3.18.3: если ни одна грань не годится для жилы (блок наглухо закрыт
        // соседями — под землёй, под листвой, в объёме каменного тела), он всё
        // равно заражается — напрямую, без жил, за ту же биомассу.
        // Buried blocks cannot bypass veins and T4 absorption.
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
                                        RandomSource random, boolean sourceAnchored, boolean sourceIsVein, boolean growthAllowed, boolean paid, java.util.UUID sourceHive) {
        boolean bufferSupport = InfestationMappings.isReinfectableBuffer(host);
        Object supportEntity = level.getBlockEntity(hostPos);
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
                                && host.equals(level.getBlockState(hostPos)) && level.getBlockEntity(hostPos) == supportEntity
                                && (bufferSupport ? paidCoverage(level, hostPos) == 0 : eligibleHost(level, hostPos, host))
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
