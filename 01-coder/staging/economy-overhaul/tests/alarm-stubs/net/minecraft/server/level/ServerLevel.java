package net.minecraft.server.level;
import java.util.*; import net.minecraft.core.BlockPos; import net.minecraft.world.entity.*; import net.minecraft.world.level.block.state.BlockState;
public class ServerLevel extends net.minecraft.world.level.Level {
 public final Map<BlockPos,BlockState> states=new HashMap<>(); public final Map<BlockPos,Object> bes=new HashMap<>(); public final Map<UUID,Entity> entities=new HashMap<>();
 public final Map<BlockPos,com.carnis.mod.economy.HiveOwnership.BlockBinding> organs=new HashMap<>(),eyes=new HashMap<>();
 public final Map<BlockPos,BlockPos> links=new HashMap<>(); public final List<BlockPos> hearts=new ArrayList<>(),eyePositions=new ArrayList<>();
 public final java.util.Random random=new java.util.Random(22); public Runnable finalizeHook; public int spawns, attempts, throttled; public boolean uncertain, throwSpawn; public LivingEntity lastChild; public long time=40;
 public final List<Mob> population=new ArrayList<>(), orders=new ArrayList<>();
 public boolean hasChunkAt(BlockPos p){return true;} public BlockState getBlockState(BlockPos p){return states.getOrDefault(p,new BlockState(null));} public Object getBlockEntity(BlockPos p){return bes.get(p);}
 public Entity getEntity(UUID id){return entities.get(id);} public long getGameTime(){return time;} public Dim dimension(){return new Dim();} public static class Dim { public Object location(){return "overworld";} }
 public <T extends Entity> List<T> getEntitiesOfClass(Class<T> t,net.minecraft.world.phys.AABB box,java.util.function.Predicate<T> f){var a=new ArrayList<T>(); for(Mob m:population) if(t.isInstance(m) && f.test(t.cast(m)))a.add(t.cast(m)); return a;}
 public Object getCurrentDifficultyAt(BlockPos p){return null;} public boolean noCollision(Entity e){return true;}
 }
