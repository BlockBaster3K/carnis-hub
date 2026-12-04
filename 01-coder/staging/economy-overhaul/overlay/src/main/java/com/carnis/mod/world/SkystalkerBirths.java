package com.carnis.mod.world;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.CarnisSkystalkerEntity;
import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.init.ModEntities;
import com.carnis.mod.init.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.AABB;

/**
 * Рождение Небокрыла (carnis_skystalker) из желудочной купели.
 *
 * <p>Экономический эксперимент: переваривание → с шансом
 * {@value #SPAWN_CHANCE} рождается Небокрыл; действует пространственный лимит;
 * условие рождения — фаза заражения ≥ 2 (тот же предикат, что у Плоторождённого:
 * живой Разумный нерв рядом либо плотная застройка Ульём в чанке).
 *
 * <p>Вызывается из {@link GastricBasins#onGastricAcidDeath} на каждое переваривание.
 */
public final class SkystalkerBirths {

    /** Шанс рождения Небокрыла за одно переваривание (10 %). */
    public static final float SPAWN_CHANCE = 0.10F;

    /** Spatial cap counts loaded mobs, not hive ownership or unloaded entities. */
    private static final double CAP_RADIUS = 32.0D;

    private SkystalkerBirths() {
    }

    public static void onBasinDigestion(ServerLevel server, BlockPos basin) {
        if (server.random.nextFloat() >= SPAWN_CHANCE) {
            return;
        }
        if (!FleshbornBirths.isInfectionPhaseAtLeastTwo(server, basin)) {
            return;
        }
        int cap = CarnisConfig.SERVER.basinSkystalkerCap.get();
        if (cap <= 0 || server.getEntitiesOfClass(CarnisSkystalkerEntity.class,
                new AABB(basin).inflate(CAP_RADIUS), Entity::isAlive).size() >= cap) return;
        CarnisSkystalkerEntity stalker = ModEntities.SKYSTALKER.get().create(server);
        if (stalker == null) {
            return;
        }
        stalker.moveTo(basin.getX() + 0.5D, basin.getY() + 2.0D, basin.getZ() + 0.5D,
                server.random.nextFloat() * 360.0F, 0.0F);
        stalker.setDeltaMovement(0.0D, 0.5D, 0.0D);
        stalker.hasImpulse = true;
        var ticket = com.carnis.mod.economy.BasinEconomy.begin(server, basin,
                com.carnis.mod.economy.HiveSpendJournal.Action.BASIN_SKYSTALKER, stalker);
        if (ticket == null || !com.carnis.mod.economy.BasinEconomy.spawn(server, ticket, stalker)) {
            return;
        }
        server.sendParticles(ParticleTypes.CRIMSON_SPORE,
                basin.getX() + 0.5D, basin.getY() + 1.2D, basin.getZ() + 0.5D,
                24, 0.6D, 0.2D, 0.6D, 0.02D);
        server.playSound(null, basin, ModSounds.HIVE_SPAWN_ALERT.get(),
                SoundSource.HOSTILE, 1.1F, 0.6F);
        CarnisMod.LOGGER.info("Желудочная купель в {} родила Небокрыла (фаза ≥2, лимит поблизости)", basin);
    }
}
