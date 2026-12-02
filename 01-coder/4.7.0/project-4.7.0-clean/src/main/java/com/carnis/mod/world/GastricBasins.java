package com.carnis.mod.world;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.block.entity.StomachPoolBlockEntity;
import com.carnis.mod.entity.FleshAmalgamEntity;
import com.carnis.mod.init.ModDamageTypes;
import com.carnis.mod.init.ModEntities;
import com.carnis.mod.init.ModFluids;
import com.carnis.mod.init.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

/**
 * Желудочная купель Улья (решение заказчика 2026-11-29).
 *
 * <p>Структура, которую строит личинка-отпрыск на плите 5×5 из живой плоти:
 * центр 3×3 — источники желудочного сока вровень с полом, кольцо — обычная
 * плоть, нижний слой — твёрдый (сок не просачивается). Верх открыт.
 *
 * <p>Зачем купель:
 * <ul>
 *   <li>Око Разума / Всевидящее Око <b>заводит в неё поддающихся пси-воздействию</b>
 *       мобов — мирных и враждебных (не члены Улья, не боссы, не приручённые, не
 *       зарезервированные на переваривание бассейном/пастью) — см.
 *       {@link #herdPsiSusceptible}, вызывается из тиков Ока; трансом
 *       ({@code HypnosisEvents}) моб идёт в купель с приоритетом выше своей воли;</li>
 *   <li>заражённые мобы <b>сами бредут</b> в ближайшую целую купель — см.
 *       {@code InfectedBasinGoal}: перерождение во Плоторождённого;</li>
 *   <li>из трёх «чужих» существ (или из четырёх РАЗНЫХ заражённых мобов Улья)
 *       переваренных в купели <b>рождается Амальгама плоти</b> — см.
 *       {@link #onGastricAcidDeath};</li>
 *   <li>купель — ещё и источник <b>Плоторождённых</b> (обычная единица Улья):
 *       каждое переваривание с подавляющей вероятностью изрыгает Плоторождённого —
 *       см. {@link FleshbornBirths#onBasinDigestion};</li>
 *   <li>позиции купелей хранятся в {@link CarnisWorldData} (переживают перезапуск),
 *       протухшие записи (купель разрушена/осушена) отсеиваются при первом обращении.</li>
 * </ul>
 */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class GastricBasins {
    /** Сколько мобов должно быть переварено в одной купели, чтобы из неё родилась Амальгама. */
    public static final int AMALGAM_DIGEST_THRESHOLD = 3;
    /** Сколько существ Око загоняет в купель за один проход. */
    public static final int HERD_LIMIT = 3;

    private GastricBasins() {
    }

    /** Боссы и приручённые/подчинённые Оку не поддаются (владельцы и боссы — как везде). */
    private static boolean isPsiSusceptible(Mob mob) {
        if (mob instanceof net.minecraft.world.entity.TamableAnimal tame && tame.isTame()) return false;
        net.minecraft.world.entity.EntityType<?> t = mob.getType();
        if (t == net.minecraft.world.entity.EntityType.ENDER_DRAGON
                || t == net.minecraft.world.entity.EntityType.WITHER
                || t == net.minecraft.world.entity.EntityType.ELDER_GUARDIAN
                || t == net.minecraft.world.entity.EntityType.WARDEN) return false;
        // Заражённые Ульём мобы идут в купель сами (InfectedBasinGoal).
        return !com.carnis.mod.event.InfectionHandler.isInfected(mob);
    }

    /**
     * Заводит поддающихся пси-воздействию мобов (мирных и враждебных) в
     * ближайшую целую купель в радиусе Ока. Не члены Улья, не заражённые,
     * не зарезервированные на переваривание, не Амальгамы, не боссы, не
     * приручённые. Механизм — транс ({@code HypnosisEvents}, приоритет 1):
     * моб идёт к купели с приоритетом выше собственной воли; купель сама
     * доведёт его (желудочный сок). Транс обновляется на каждый проход Ока.
     */
    public static void herdPsiSusceptible(ServerLevel server, BlockPos eyePos, int radius) {
        List<BlockPos> basins = new ArrayList<>(CarnisWorldData.get(server).gastricBasinPositions());
        if (basins.isEmpty()) return;

        // Отсеиваем и заодно лечим реестр от разрушенных купелей.
        BlockPos basin = null;
        double bestDistance = Double.MAX_VALUE;
        for (BlockPos candidate : basins) {
            if (!server.hasChunkAt(candidate) || server.isOutsideBuildHeight(candidate)) continue;
            // Keep records on unavailable chunks and damaged basins; digestion counters
            // survive unloading and repairs. Only destination eligibility is filtered.
            if (!HiveCommand.usableBasin(server, candidate)) continue;
            double d = candidate.distSqr(eyePos);
            if (d < bestDistance) { bestDistance = d; basin = candidate; }
        }
        if (basin == null || bestDistance > (double) radius * radius) return;

        final BlockPos target = basin;
        AABB area = new AABB(eyePos).inflate(radius);
        List<Mob> candidates = server.getEntitiesOfClass(Mob.class, area, mob ->
                mob.isAlive() && !mob.isRemoved()
                        && !NeuralMossBlock.isHive(mob)
                        && !(mob instanceof FleshAmalgamEntity)
                        && isPsiSusceptible(mob)
                        && !StomachPoolBlockEntity.isReservedForDigestion(server, mob));

        candidates.sort(Comparator.comparingDouble(mob ->
                mob.distanceToSqr(target.getX() + 0.5D, target.getY(), target.getZ() + 0.5D)));

        int herded = 0;
        for (Mob mob : candidates) {
            if (herded >= HERD_LIMIT) break;
            // Транс с приоритетом 1: моб бросает своё дело и идёт в купель.
            com.carnis.mod.event.HypnosisEvents.apply(mob, server, target);
            herded++;
        }
    }

    /** 0: unavailable/broken, 1: compact 3x3, 2: large 5x5. Never load chunks. */
    public static int basinKind(ServerLevel server, BlockPos basin) {
        if (server.isOutsideBuildHeight(basin) || !server.hasChunkAt(basin)
                || !server.getFluidState(basin).is(ModFluids.GASTRIC_ACID_SOURCE.get())) return 0;
        if (matchesBasin(server, basin, 2)) return 2;
        return matchesBasin(server, basin, 1) ? 1 : 0;
    }

    private static boolean matchesBasin(ServerLevel server, BlockPos basin, int radius) {
        for (int dx = -radius; dx <= radius; dx++) for (int dz = -radius; dz <= radius; dz++) {
            BlockPos cell = basin.offset(dx, 0, dz);
            BlockPos support = cell.below();
            if (server.isOutsideBuildHeight(support) || !server.hasChunkAt(cell) || !server.hasChunkAt(support)) return false;
            if (!server.getBlockState(support).isSolidRender(server, support)) return false;
            if (Math.max(Math.abs(dx), Math.abs(dz)) == radius) {
                if (!server.getBlockState(cell).is(com.carnis.mod.init.ModBlocks.ACID_FLESH.get())) return false;
            } else if (!server.getFluidState(cell).is(ModFluids.GASTRIC_ACID_SOURCE.get())) return false;
        }
        return true;
    }

    public static boolean isBasinIntact(ServerLevel server, BlockPos basin) {
        return basinKind(server, basin) != 0;
    }

    private static boolean canCountDigestion(ServerLevel server, BlockPos basin) {
        if (!server.hasChunkAt(basin) || server.isOutsideBuildHeight(basin)) return false;
        var fluid = server.getFluidState(basin);
        if (!fluid.is(ModFluids.GASTRIC_ACID_SOURCE.get()) && !fluid.is(ModFluids.GASTRIC_ACID_FLOWING.get())) return false;
        for (int dx = -1; dx <= 1; dx++) for (int dz = -1; dz <= 1; dz++) {
            BlockPos below = basin.offset(dx, -1, dz);
            if (server.isOutsideBuildHeight(below) || !server.hasChunkAt(below)
                    || !server.getBlockState(below).isSolidRender(server, below)) return false;
        }
        return true;
    }

    /** Сколько РАЗНЫХ заражённых жертв Улья (вид+вариант) нужно купели для сборки Амальгамы. */
    public static final int HIVE_SACRIFICE_THRESHOLD = 4;

    /**
     * Переваривание: моб, убитый желудочным соком, засчитывается ближайшей
     * целой купели.
     *
     * <p>Собрать Амальгаму плоти купель может двумя путями:
     * <ul>
     *   <li>из <b>{@value #AMALGAM_DIGEST_THRESHOLD} «чужих» существ</b>
     *       (переваренных, в т. ч. загнанных Оком);</li>
     *   <li>из <b>{@value #HIVE_SACRIFICE_THRESHOLD} РАЗНЫХ заражённых мобов Улья</b>
     *       (заражённые зомби/скелеты/криперы/пауки; уникальность — вид +
     *       боевой вариант, см. {@link HiveSacrifices#distinctKey}).
     *       Дубли ключа не засчитываются повторно.</li>
     * </ul>
     *
     * <p>Заодно купель работает как «котёл» Плоторождённых: любое переваривание
     * с шансом {@link FleshbornBirths#SPAWN_CHANCE} изрыгает Плоторождённого
     * (обычная единица Улья, потолок — {@link FleshbornBirths#MAX_FLESHBORN_NEARBY}
     * в радиусе {@link FleshbornBirths#NEARBY_RADIUS} блоков).
     */
    @SubscribeEvent
    public static void onGastricAcidDeath(LivingDeathEvent event) {
        if (!(event.getEntity().level() instanceof ServerLevel server)) return;
        if (!event.getSource().is(ModDamageTypes.GASTRIC_ACID)) return;
        LivingEntity victim = event.getEntity();
        boolean infectedHive = HiveSacrifices.isInfectedHiveMob(victim);
        if (!infectedHive && NeuralMossBlock.isHive(victim)) return;

        List<BlockPos> basins = CarnisWorldData.get(server).gastricBasinPositions();
        if (basins.isEmpty()) return;

        BlockPos basin = null;
        double bestDistance = Double.MAX_VALUE;
        for (BlockPos candidate : basins) {
            if (!server.hasChunkAt(candidate)) continue;
            if (!canCountDigestion(server, candidate)) continue;
            double d = candidate.distSqr(victim.blockPosition());
            if (d < bestDistance) { bestDistance = d; basin = candidate; }
        }
        if (basin == null) return;

        if (infectedHive) {
            // Путь заражённых жертв Улья: нужны HIVE_SACRIFICE_THRESHOLD РАЗНЫХ.
            String distinctKey = HiveSacrifices.distinctKey(victim);
            long distinct = CarnisWorldData.get(server).noteGastricBasinHiveSacrifice(basin, distinctKey);
            if (distinct >= HIVE_SACRIFICE_THRESHOLD) {
                spawnAmalgam(server, basin,
                        "собрана из " + distinct + " РАЗНЫХ заражённых жертв Улья");
            } else {
                server.sendParticles(net.minecraft.core.particles.ParticleTypes.BUBBLE_POP,
                        basin.getX() + 0.5D, basin.getY() + 0.8D, basin.getZ() + 0.5D,
                        12, 0.4D, 0.15D, 0.4D, 0.02D);
            }
        } else {
            // Путь «чужих» существ: работает как раньше.
            long digested = CarnisWorldData.get(server).noteGastricBasinDigestion(basin);
            if (digested >= AMALGAM_DIGEST_THRESHOLD) {
                spawnAmalgam(server, basin, "переваренных: " + digested);
            } else {
                server.sendParticles(net.minecraft.core.particles.ParticleTypes.BUBBLE_POP,
                        basin.getX() + 0.5D, basin.getY() + 0.8D, basin.getZ() + 0.5D,
                        12, 0.4D, 0.15D, 0.4D, 0.02D);
            }
        }

        // Та же купель — источник Плоторождённых (обычная единица Улья, часто).
        FleshbornBirths.onBasinDigestion(server, basin);
        SkystalkerBirths.onBasinDigestion(server, basin);
    }

    /**
     * Рождение Амальгамы из купели. Не плодит вторую Амальгаму, пока первая
     * жива рядом (в этом случае очки сборки обнуляются, жертв предстоит
     * собирать заново). При успехе обнуляются оба очковых набора купели.
     */
    private static void spawnAmalgam(ServerLevel server, BlockPos basin, String assemblySource) {
        AABB search = new AABB(basin).inflate(96.0D);
        boolean amalgamNearby = !server.getEntitiesOfClass(FleshAmalgamEntity.class, search,
                Entity::isAlive).isEmpty();
        if (amalgamNearby) {
            CarnisWorldData.get(server).resetGastricBasinAssembly(basin);
            return;
        }

        FleshAmalgamEntity amalgam = ModEntities.FLESH_AMALGAM.get().create(server);
        if (amalgam == null) return;
        amalgam.moveTo(basin.getX() + 0.5D, basin.getY() + 1.0D, basin.getZ() + 0.5D,
                server.random.nextFloat() * 360.0F, 0.0F);
        amalgam.setPersistenceRequired();
        if (!server.addFreshEntity(amalgam)) return;

        CarnisWorldData.get(server).resetGastricBasinAssembly(basin);
        server.playSound(null, basin, ModSounds.AMALGAM_ROAR.get(), SoundSource.HOSTILE, 1.2F, 0.8F);
        server.sendParticles(net.minecraft.core.particles.ParticleTypes.CRIMSON_SPORE,
                basin.getX() + 0.5D, basin.getY() + 1.0D, basin.getZ() + 0.5D,
                32, 0.6D, 0.4D, 0.6D, 0.02D);
        CarnisMod.LOGGER.info("Желудочная купель в {} породила Амальгаму плоти ({})", basin, assemblySource);
        for (net.minecraft.server.level.ServerPlayer player : server.players()) {
            if (player.distanceToSqr(basin.getX(), basin.getY(), basin.getZ()) <= 64.0D * 64.0D) {
                player.sendSystemMessage(Component.translatable("message.carnis.gastric_basin_amalgam"));
            }
        }
    }
}
