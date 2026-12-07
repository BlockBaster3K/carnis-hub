package net.minecraft.server.level;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;
import java.util.HashMap;
import java.util.Map;
public class ServerLevel extends net.minecraft.world.level.Level {
    public final java.util.List<net.minecraft.server.level.ServerPlayer> testPlayers = new java.util.ArrayList<>();
    public final java.util.List<net.minecraft.core.BlockPos> testInfectionPositions = new java.util.ArrayList<>();
    public java.util.List<net.minecraft.server.level.ServerPlayer> players() { return testPlayers; }
    public static class Border { public boolean allowed=true; public boolean isWithinBounds(net.minecraft.core.BlockPos pos) { return allowed; } }
    public final Border testBorder=new Border();
    public Border getWorldBorder() { return testBorder; }
    public int testSuperFluidTicks;
    public com.carnis.mod.block.entity.PulsingHeartBlockEntity testHeart;
    public Object testBlockEntity;
    public boolean testChunkLoaded = true;
    public final java.util.Set<String> testUnloadedChunks = new java.util.HashSet<>();
    public final class TestChunk {
        private final int x,z;
        TestChunk(int x, int z) { this.x=x; this.z=z; }
        public java.util.Map<net.minecraft.core.BlockPos,Object> getBlockEntities() {
            java.util.Map<net.minecraft.core.BlockPos,Object> result = new java.util.HashMap<>();
            for (var e : testBlockEntities.entrySet())
                if ((e.getKey().getX() >> 4) == x && (e.getKey().getZ() >> 4) == z) result.put(e.getKey(),e.getValue());
            return result;
        }
    }
    public final class TestChunkSource {
        public TestChunk getChunkNow(int x,int z) {
            return !testChunkLoaded || testUnloadedChunks.contains(x + "," + z) ? null : new TestChunk(x,z);
        }
    }
    public TestChunkSource getChunkSource() { return new TestChunkSource(); }
    public long testTime;
    public net.minecraft.util.RandomSource random = new net.minecraft.util.RandomSource() { java.util.Random r=new java.util.Random(42); public int nextInt(int b){return r.nextInt(b);} public float nextFloat(){return r.nextFloat();} };
    public net.minecraft.util.RandomSource getRandom(){return random;}
    public void levelEvent(int a, net.minecraft.core.BlockPos p,int id){}
    public boolean setBlock(net.minecraft.core.BlockPos p, net.minecraft.world.level.block.state.BlockState s,int flags){testStates.put(p,s);return true;}
    public boolean testBasinIntact = true;
    public int testBasinRadius = 1;
    public boolean testSetBlockSucceeds = true, testFleshEntity = true, testSetThrowsAfter = false;
    public Runnable testSetHook, testRemoveHook;
    public int testSetCalls;
    public boolean testSpawnThrows, testSpawnThrowsAfter, testSpawnFalseAfter;
    public Runnable testSpawnHook, testSpawnAfterHook;
    public boolean testPhase = true, testSpawn = true, testGriefing = true, testRemoveSucceeds = true;
    public int testSpawns;
    public final java.util.List<net.minecraft.world.entity.Entity> testPopulation = new java.util.ArrayList<>();
    public <T extends net.minecraft.world.entity.Entity> java.util.List<T> getEntitiesOfClass(Class<T> type, net.minecraft.world.phys.AABB area, java.util.function.Predicate<? super T> predicate) {
        java.util.List<T> result = new java.util.ArrayList<>();
        for (var e : testPopulation) if (type.isInstance(e) && predicate.test(type.cast(e))) result.add(type.cast(e));
        return result;
    }
    public boolean addFreshEntity(net.minecraft.world.entity.Entity e) { if (testSpawnThrows) throw new IllegalStateException("injected insertion error"); if (testSpawnHook != null) testSpawnHook.run(); if (!testSpawn) return false; testSpawns++; testPopulation.add(e); testEntities.put(e.getUUID(), e); if (testSpawnAfterHook != null) testSpawnAfterHook.run(); if (testSpawnThrowsAfter) throw new IllegalStateException("injected after insertion"); return !testSpawnFalseAfter; }
    public void sendParticles(Object particle,double x,double y,double z,int n,double dx,double dy,double dz,double speed) { }
    public void playSound(Object player,net.minecraft.core.BlockPos pos,Object sound,Object source,float volume,float pitch) { }
    public final java.util.Map<net.minecraft.core.BlockPos, net.minecraft.world.level.block.state.BlockState> testStates = new java.util.HashMap<>();
    public final java.util.Map<net.minecraft.core.BlockPos, Object> testBlockEntities = new java.util.HashMap<>();
    public final java.util.Set<net.minecraft.core.BlockPos> testUnloaded = new java.util.HashSet<>();
    public final net.minecraft.world.level.block.state.BlockState testState = new net.minecraft.world.level.block.state.BlockState();
    public final java.util.Map<java.util.UUID, Object> testEntities = new java.util.HashMap<>();
    public Object getEntity(java.util.UUID id) { return testEntities.get(id); }
    public net.minecraft.world.level.block.state.BlockState getBlockState(net.minecraft.core.BlockPos pos) { return testStates.getOrDefault(pos, testState); }
    public long getGameTime() { return testTime; }
    public net.minecraft.world.level.material.FluidState getFluidState(net.minecraft.core.BlockPos pos) { return new net.minecraft.world.level.material.FluidState(); }
    public boolean setBlockAndUpdate(net.minecraft.core.BlockPos pos, net.minecraft.world.level.block.state.BlockState state) {
        testSetCalls++;
        if (!testSetBlockSucceeds) return false;
        testStates.put(pos, state);
        if (state.is(com.carnis.mod.init.ModBlocks.BIOMASS_REMAINS.get()))
            testBlockEntities.put(pos, new com.carnis.mod.block.entity.BiomassRemainsBlockEntity());
        else if (state.is(com.carnis.mod.init.ModBlocks.RIB_BARRICADE.get()))
            testBlockEntities.put(pos, new com.carnis.mod.block.entity.HiveStructureBlockEntity());
        else if (state.is(com.carnis.mod.init.ModBlocks.SYNAPTIC_PYLON.get()))
            testBlockEntities.put(pos, new com.carnis.mod.block.entity.HiveStructureBlockEntity());
        else if (state.is(com.carnis.mod.init.ModBlocks.THORN_WHIP.get()))
            testBlockEntities.put(pos, new com.carnis.mod.block.entity.ThornWhipBlockEntity());
        else if (state.is(com.carnis.mod.init.ModBlocks.SENTINEL_SPIRE.get()))
            testBlockEntities.put(pos, new com.carnis.mod.block.entity.SentinelBeaconBlockEntity());
        else if (state.is(com.carnis.mod.init.ModBlocks.FLESH_BULB.get()))
            testBlockEntities.put(pos, new com.carnis.mod.block.entity.FleshBulbBlockEntity());
        else if (state.is(com.carnis.mod.init.ModBlocks.GASTRIC_BASIN_ANCHOR.get()))
            testBlockEntities.put(pos, new com.carnis.mod.block.entity.GastricBasinAnchorBlockEntity());
        else if (com.carnis.mod.economy.TissueBufferEconomy.kind(state) != null)
            testBlockEntities.put(pos, new com.carnis.mod.block.entity.HiveStructureBlockEntity());
        else if (state.is(com.carnis.mod.init.ModBlocks.FLESH_VEINS.get()) && testFleshEntity)
            testBlockEntities.put(pos, new com.carnis.mod.block.entity.FleshVeinsBlockEntity(pos));
        else if (com.carnis.mod.economy.ReinfectBufferEconomy.kind(state) != null && testFleshEntity)
            testBlockEntities.put(pos, new com.carnis.mod.block.entity.FleshTransitionBlockEntity());
        else testBlockEntities.remove(pos);
        if (testSetHook != null) testSetHook.run();
        if (testSetThrowsAfter) throw new IllegalArgumentException("injected after mutation");
        return true;
    }
    public boolean isEmptyBlock(net.minecraft.core.BlockPos pos) { return getBlockState(pos).isAir(); }
    public boolean testNoCollision = true;
    public boolean noCollision(net.minecraft.world.entity.Entity entity) { return testNoCollision; }
    public boolean isOutsideBuildHeight(net.minecraft.core.BlockPos pos) { return pos.y() < -64 || pos.y() >= 320; }
    public boolean removeBlock(net.minecraft.core.BlockPos pos, boolean moving) {
        if (!testRemoveSucceeds) return false;
        testStates.put(pos, new net.minecraft.world.level.block.state.BlockState()); testBlockEntities.remove(pos);
        if (testRemoveHook != null) testRemoveHook.run(); return true;
    }
    public boolean isInWorldBounds(net.minecraft.core.BlockPos pos) { return pos.y() >= -64 && pos.y() < 320; }
    public boolean hasChunkAt(net.minecraft.core.BlockPos pos) { return testChunkLoaded && !testUnloaded.contains(pos); }
    public Object getBlockEntity(net.minecraft.core.BlockPos pos) { return testBlockEntities.getOrDefault(pos, testBlockEntity); }
    private final MinecraftServer server;
    private final String dimension;
    private final Storage storage = new Storage();
    public ServerLevel(MinecraftServer server, String dimension) { this.server = server; this.dimension = dimension; }
    public MinecraftServer getServer() { return server; }
    public String dimension() { return dimension; }
    public Storage getDataStorage() { return storage; }
    public static final class Storage {
        public final Map<String,SavedData> entries = new HashMap<>();
        public void set(String name, SavedData data) { entries.put(name, data); }
        public <T extends SavedData> T computeIfAbsent(java.util.function.Function<net.minecraft.nbt.CompoundTag,T> load,java.util.function.Supplier<T> create,String name){return (T)entries.computeIfAbsent(name,k->create.get());}
    }
}
