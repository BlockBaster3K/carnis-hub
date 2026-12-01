package com.carnis.mod.world;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.CarnisSkystalkerEntity;
import com.carnis.mod.init.ModEntities;
import com.carnis.mod.init.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;

/**
 * Рождение Небокрыла (carnis_skystalker) из желудочной купели.
 *
 * <p>Решение Директора 2026-11-30: переваривание → с шансом
 * {@value #SPAWN_CHANCE} рождается Небокрыл; популяционный лимит НЕ вводится;
 * условие рождения — фаза заражения ≥ 2 (тот же предикат, что у Плоторождённого:
 * живой Разумный нерв рядом либо плотная застройка Ульём в чанке).
 *
 * <p>Вызывается из {@link GastricBasins#onGastricAcidDeath} на каждое переваривание.
 */
public final class SkystalkerBirths {

    /** Шанс рождения Небокрыла за одно переваривание (10 %). */
    public static final float SPAWN_CHANCE = 0.10F;

    private SkystalkerBirths() {
    }

    public static void onBasinDigestion(ServerLevel server, BlockPos basin) {
        if (server.random.nextFloat() >= SPAWN_CHANCE) {
            return;
        }
        if (!FleshbornBirths.isInfectionPhaseAtLeastTwo(server, basin)) {
            return;
        }
        CarnisSkystalkerEntity stalker = ModEntities.SKYSTALKER.get().create(server);
        if (stalker == null) {
            return;
        }
        stalker.moveTo(basin.getX() + 0.5D, basin.getY() + 2.0D, basin.getZ() + 0.5D,
                server.random.nextFloat() * 360.0F, 0.0F);
        stalker.setDeltaMovement(0.0D, 0.5D, 0.0D);
        stalker.hasImpulse = true;
        if (!server.addFreshEntity(stalker)) {
            return;
        }
        server.sendParticles(ParticleTypes.CRIMSON_SPORE,
                basin.getX() + 0.5D, basin.getY() + 1.2D, basin.getZ() + 0.5D,
                24, 0.6D, 0.2D, 0.6D, 0.02D);
        server.playSound(null, basin, ModSounds.HIVE_SPAWN_ALERT.get(),
                SoundSource.HOSTILE, 1.1F, 0.6F);
        CarnisMod.LOGGER.info("Желудочная купель в {} родила Небокрыла (фаза ≥2, без лимита)", basin);
    }
}
