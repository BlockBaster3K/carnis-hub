package net.minecraft.server.level;
import net.minecraft.core.BlockPos;
public class ServerPlayer extends net.minecraft.world.entity.player.Player {
    public float infection;
    public boolean capabilityPresent=true;
    public final com.carnis.mod.capability.biomass.PlayerBiomassData biomass = new com.carnis.mod.capability.biomass.PlayerBiomassData();
    public ServerPlayer(BlockPos p){testPos=p;}
    public net.minecraftforge.common.util.LazyOptional<com.carnis.mod.capability.biomass.PlayerBiomassData> getCapability(Object ignored) {
        return new net.minecraftforge.common.util.LazyOptional<>(capabilityPresent ? biomass : null);
    }
}
