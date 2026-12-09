package com.carnis.mod.world.infection;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.economy.HeartSeedFleshEconomy;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;

/** One horizontal eight-ray star on the support layer, never the supporting centre. */
public final class HeartBirthInfection {
    private HeartBirthInfection() { }
    public static void apply(ServerLevel level, PulsingHeartBlockEntity heart) {
        if (level == null || heart == null || heart.economicHiveId() == null) return;
        BlockPos pos=heart.getBlockPos(); int eligible=0, applied=0;
        for(int radius=1;radius<=3;radius++) for(int x=-1;x<=1;x++) for(int z=-1;z<=1;z++) {
            if (x==0 && z==0) continue;
            BlockPos target=pos.offset(x*radius,-1,z*radius);
            if (!VeinMutationEngine.loaded(level,target) || VeinMutationEngine.shocked(level,target)
                    || !level.getWorldBorder().isWithinBounds(target)) continue;
            var old=level.getBlockState(target);
            if (!VeinMutationEngine.eligibleHost(level,target,old)) continue;
            var mapped=InfestationMappings.blockOf(InfestationMappings.familyOf(old));
            if (mapped==null) continue;
            eligible++;
            if (HeartSeedFleshEconomy.seed(level,heart,target,old,ModBlocks.LIVING_FLESH.get().defaultBlockState(),
                    () -> VeinMutationEngine.loaded(level,target) && !VeinMutationEngine.shocked(level,target)
                            && level.getWorldBorder().isWithinBounds(target) && old.equals(level.getBlockState(target))
                            && VeinMutationEngine.eligibleHost(level,target,old)
                            && InfestationMappings.blockOf(InfestationMappings.familyOf(old))==mapped)) applied++;
        }
        CarnisMod.LOGGER.info("[CarnisEconomy] event=heart_birth_star heart={} hive={} candidates=24 eligible={} settled={} cost=0 world_save_atomic=false",pos,heart.economicHiveId(),eligible,applied);
    }
}
