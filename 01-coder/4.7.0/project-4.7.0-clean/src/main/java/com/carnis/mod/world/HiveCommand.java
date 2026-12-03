package com.carnis.mod.world;

import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.entity.CerebralNexusEntity;
import com.carnis.mod.entity.HivemindLinkedMob;
import com.carnis.mod.event.InfectionHandler;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.phys.AABB;
import java.util.Comparator;
import java.util.UUID;

/** Server-side decisions use loaded entities and registered structures only. */
public final class HiveCommand {
    public static final int RADIUS = 96;
    private HiveCommand() { }

    public static CerebralNexusEntity resolveNexus(ServerLevel level, BlockPos origin, UUID preferred) {
        if (preferred != null && level.getEntity(preferred) instanceof CerebralNexusEntity nexus
                && nexus.isAlive() && nexus.blockPosition().distSqr(origin) <= RADIUS * RADIUS) return nexus;
        return level.getEntitiesOfClass(CerebralNexusEntity.class, new AABB(origin).inflate(RADIUS),
                n -> n.isAlive() && n.blockPosition().distSqr(origin) <= RADIUS * RADIUS).stream()
                .min(Comparator.comparingDouble((CerebralNexusEntity n) -> n.blockPosition().distSqr(origin))
                        .thenComparing(CerebralNexusEntity::getUUID)).orElse(null);
    }

    /** Big basins take precedence over mini-basins, then distance and coordinates. */
    public static BlockPos preferredBasin(ServerLevel level, BlockPos origin, int radius) {
        BlockPos best = null;
        int bestKind = 0;
        double bestDistance = Double.MAX_VALUE;
        for (BlockPos pos : CarnisWorldData.get(level).gastricBasinPositions()) {
            double distance = pos.distSqr(origin);
            if (distance > (double) radius * radius || !level.hasChunkAt(pos)) continue;
            int kind = GastricBasins.basinKind(level, pos);
            if (kind == 0) continue;
            if (kind > bestKind || kind == bestKind && (distance < bestDistance
                    || distance == bestDistance && (best == null || pos.asLong() < best.asLong()))) {
                best = pos; bestKind = kind; bestDistance = distance;
            }
        }
        return best;
    }

    /** A mini-basin is a destination only when a live loaded Nexus controls the area. */
    public static boolean usableBasin(ServerLevel level, BlockPos pos) {
        int kind = GastricBasins.basinKind(level, pos);
        return kind == 2 || kind == 1 && resolveNexus(level, pos, null) != null;
    }

    /** Suppression applies to the organ's heart, not to an unrelated distant Hive. */
    public static boolean oldOrganSuppressed(ServerLevel level, BlockPos organ) {
        PulsingHeartBlockEntity heart = HiveNetwork.nearestHeart(level, organ, 32);
        CerebralNexusEntity nexus = heart == null ? resolveNexus(level, organ, null) : heart.controllingNexus(level);
        return nexus != null && preferredBasin(level, nexus.blockPosition(), RADIUS) != null;
    }

    public static boolean isPeacefulPrey(Mob mob) {
        MobCategory category = mob.getType().getCategory();
        boolean peaceful = category == MobCategory.CREATURE || category == MobCategory.AMBIENT
                || category == MobCategory.WATER_CREATURE || category == MobCategory.WATER_AMBIENT
                || category == MobCategory.UNDERGROUND_WATER_CREATURE
                || mob instanceof net.minecraft.world.entity.npc.AbstractVillager
                || mob instanceof net.minecraft.world.entity.animal.IronGolem
                || mob instanceof net.minecraft.world.entity.animal.SnowGolem;
        return peaceful && com.carnis.mod.event.StomachPoolAttractEvents.isAllowedType(mob.getType())
                && !(mob instanceof TamableAnimal tame && tame.isTame())
                && !(mob instanceof net.minecraft.world.entity.animal.horse.AbstractHorse horse && horse.isTamed())
                && !(mob instanceof HivemindLinkedMob) && !NeuralMossBlock.isHive(mob)
                && !InfectionHandler.isInfected(mob);
    }
}
