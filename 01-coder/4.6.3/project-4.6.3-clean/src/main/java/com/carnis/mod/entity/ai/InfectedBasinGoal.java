package com.carnis.mod.entity.ai;

import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.event.InfectionHandler;
import com.carnis.mod.world.CarnisWorldData;
import com.carnis.mod.world.GastricBasins;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.EntityType;

import java.util.EnumSet;
import java.util.List;

/**
 * Заражённый моб САМ бредёт к ближайшей целой желудочной купели
 * (заказчик 2026-11-30): заражение берёт его разум — перерождение во
 * Плоторождённого предпочтительнее поглощения бассейном/пастью.
 *
 * <p>Приоритет 1 (как у транса Ока): важнее боя и блуждания. Внутри купели
 * моб стоит в желудочном соке и не выбегает из него — сок добьёт его,
 * смерть от сока засчитывается купели (см. {@code GastricBasins} и
 * {@code FleshbornBirths}). Члены Улья, Амальгамы, боссы и приручённые
 * мобы в купель сами не идут.
 */
public final class InfectedBasinGoal extends Goal {
    private static final double SEARCH_RADIUS = 32.0D;
    private static final double RADIUS_SQUARED = SEARCH_RADIUS * SEARCH_RADIUS;
    private static final int SEARCH_INTERVAL = 20;
    private static final int REPATH_INTERVAL = 10;
    private static final int TRAVEL_LIMIT = 1200;
    private static final double PATH_SPEED = 1.0D;
    private static final double INSIDE_DISTANCE_SQUARED = 1.5D * 1.5D;

    private final Mob mob;
    private BlockPos basin;
    private long nextSearch;
    private int travelTicks;
    private int nextRepath;

    public InfectedBasinGoal(Mob mob) {
        this.mob = mob;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    private boolean eligible() {
        if (!mob.isAlive() || mob.isRemoved()) return false;
        if (!InfectionHandler.isInfected(mob)) return false;
        if (NeuralMossBlock.isHive(mob)) return false;
        if (mob instanceof com.carnis.mod.entity.FleshAmalgamEntity) return false;
        if (mob instanceof TamableAnimal tame && tame.isTame()) return false;
        EntityType<?> t = mob.getType();
        return t != EntityType.ENDER_DRAGON && t != EntityType.WITHER
                && t != EntityType.ELDER_GUARDIAN && t != EntityType.WARDEN;
    }

    private static double distanceSquared(Mob mob, BlockPos pos) {
        return mob.distanceToSqr(pos.getX() + 0.5D, pos.getY() + 0.5D, pos.getZ() + 0.5D);
    }

    private boolean insideBasin() {
        if (basin == null) return false;
        return distanceSquared(mob, basin) <= INSIDE_DISTANCE_SQUARED
                && mob.level().getFluidState(basin).is(com.carnis.mod.init.ModFluids.GASTRIC_ACID_SOURCE.get());
    }

    private BlockPos findBasin(ServerLevel server) {
        List<BlockPos> basins = CarnisWorldData.get(server).gastricBasinPositions();
        BlockPos best = null;
        double bestDistance = Double.MAX_VALUE;
        for (BlockPos candidate : basins) {
            if (!server.hasChunkAt(candidate) || server.isOutsideBuildHeight(candidate)) continue;
            if (!GastricBasins.isBasinIntact(server, candidate)) {
                CarnisWorldData.get(server).removeGastricBasin(candidate);
                continue;
            }
            double d = distanceSquared(mob, candidate);
            if (d <= RADIUS_SQUARED && d < bestDistance) { bestDistance = d; best = candidate; }
        }
        return best;
    }

    @Override
    public boolean canUse() {
        if (!(mob.level() instanceof ServerLevel server) || !eligible()) return false;
        long now = server.getGameTime();
        if (now < nextSearch) return basin != null;
        nextSearch = now + SEARCH_INTERVAL;
        if (basin != null && distanceSquared(mob, basin) <= RADIUS_SQUARED
                && GastricBasins.isBasinIntact(server, basin)) return true;
        basin = findBasin(server);
        return basin != null;
    }

    @Override
    public boolean canContinueToUse() {
        if (!(mob.level() instanceof ServerLevel server) || !eligible()) return false;
        if (basin == null) return false;
        if (!server.hasChunkAt(basin) || !GastricBasins.isBasinIntact(server, basin)) return false;
        return travelTicks < TRAVEL_LIMIT;
    }

    @Override
    public void start() {
        travelTicks = 0;
        nextRepath = 0;
        if (basin != null && mob.level() instanceof ServerLevel server) {
            mob.getNavigation().moveTo(basin.getX() + 0.5D, basin.getY(),
                    basin.getZ() + 0.5D, PATH_SPEED);
        }
    }

    @Override
    public boolean requiresUpdateEveryTick() { return true; }

    @Override
    public void stop() {
        basin = null;
        travelTicks = 0;
        mob.getNavigation().stop();
    }

    @Override
    public void tick() {
        if (basin == null || !(mob.level() instanceof ServerLevel server)) return;
        travelTicks++;
        if (insideBasin()) {
            // Стоим в соке и не выбегаем: заражение держит его здесь до смерти.
            mob.getNavigation().stop();
            mob.setDeltaMovement(0.0D, mob.getDeltaMovement().y, 0.0D);
            return;
        }
        if (--nextRepath <= 0) {
            nextRepath = REPATH_INTERVAL;
            mob.getNavigation().moveTo(basin.getX() + 0.5D, basin.getY() + 0.25D,
                    basin.getZ() + 0.5D, PATH_SPEED);
        }
    }
}
