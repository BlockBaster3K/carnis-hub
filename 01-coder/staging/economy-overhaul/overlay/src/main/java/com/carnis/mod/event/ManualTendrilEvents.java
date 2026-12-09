package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.economy.HiveFocusGame;
import com.carnis.mod.economy.HiveNodeIdentity;
import com.carnis.mod.economy.ManualHiveBootstrap;
import com.carnis.mod.entity.ParasiticTendrilEntity;
import net.minecraft.server.level.ServerLevel;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Mark only newly inserted artificial tendrils; actual world access waits until a later tick. */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class ManualTendrilEvents {
    private ManualTendrilEvents() { }
    @SubscribeEvent
    public static void joined(EntityJoinLevelEvent event) {
        if (event.loadedFromDisk() || !(event.getLevel() instanceof ServerLevel)
                || !(event.getEntity() instanceof ParasiticTendrilEntity tendril)
                || tendril.manualBootstrapExcluded()
                || tendril.getPersistentData().contains(HiveFocusGame.NATURAL_SOURCE)) return;
        var id=HiveNodeIdentity.readEntity(tendril.getPersistentData(),tendril.getUUID());
        if(id.isValid() && !id.isBound()) tendril.getPersistentData().putBoolean(ManualHiveBootstrap.PENDING,true);
    }
}
