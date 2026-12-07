package com.carnis.mod.world;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import java.util.*;
public final class CarnisWorldData {
    private static final Map<ServerLevel,CarnisWorldData> DATA = new WeakHashMap<>();
    private final Set<BlockPos> basins = new HashSet<>();
    public static CarnisWorldData get(ServerLevel level) { return DATA.computeIfAbsent(level, k -> new CarnisWorldData()); }
    public enum AdaptationType { FIRE }
    public long fireAdaptation, shockCalls, biomass;
    public boolean isChunkShocked(net.minecraft.world.level.ChunkPos p,long t){return false;} public boolean tryConsumeBiomassPoints(long n){if(biomass<n)return false;biomass-=n;return true;}
    public long addBiomassPoints(long value) { biomass+=value; return biomass; }
    public long getFireAdaptation() { return fireAdaptation; }
    public void addAdaptation(AdaptationType type, long amount) { fireAdaptation += amount; }
    public void extendChunkShock(net.minecraft.world.level.ChunkPos chunk, long time, long duration) { shockCalls++; }
    public void addGastricBasin(BlockPos pos) { basins.add(pos); }
    public void removeGastricBasin(BlockPos pos) { basins.remove(pos); }
    public boolean hasBasin(BlockPos pos) { return basins.contains(pos); }
}
