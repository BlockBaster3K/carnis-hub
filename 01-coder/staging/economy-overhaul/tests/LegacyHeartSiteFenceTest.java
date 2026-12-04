import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;
public final class LegacyHeartSiteFenceTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 public static void main(String[] args)throws Exception{
  var root=Files.createTempDirectory("legacy-heart-fence-");
  try{
   var l=new ServerLevel(new MinecraftServer(root),"overworld");var pos=new BlockPos(10,64,0);
   l.testStates.put(pos,ModBlocks.LIVING_FLESH.get().defaultBlockState());var flesh=new FleshTransitionBlockEntity();l.testBlockEntities.put(pos,flesh);
   check(LegacyHeartSiteFence.allowed(l,pos),"uninitialized legacy tissue allowed");
   var builder=new Mob();var seed=UUID.randomUUID();check(HiveFocusGame.infect(l,seed,builder,new BlockPos(0,64,0)),"hive");
   var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(seed).plan().hive();
   check(LegacyHeartSiteFence.allowed(l,pos),"unbound legacy allowed in initialized world");
   var tag=new CompoundTag();tag.putUUID("carnis:economy_hive",hive);flesh.loadForTest(tag);check(!LegacyHeartSiteFence.allowed(l,pos),"malformed tissue denied");
   var old=new BlockState();old.type=new Object();l.testStates.put(pos,old);l.testBlockEntities.remove(pos);
   check(SeedFleshEconomy.seed(l,builder,pos,old) && hive.equals(SeedFleshEconomy.owner(l,pos)) && !LegacyHeartSiteFence.allowed(l,pos),"confirmed paid tissue denied");
   l.testStates.put(pos,ModBlocks.LIVING_FLESH.get().defaultBlockState());l.testBlockEntities.put(pos,new FleshTransitionBlockEntity());
   var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,pos.above().offset(1,0,0).asLong(),UUID.randomUUID());
   check(data.beginSpend(claim)==HiveSpendJournal.Result.APPLIED && !LegacyHeartSiteFence.allowed(l,pos),"adjacent journal claim denied");
   check(data.settleSpend(claim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"claim released");
   check(LegacyHeartSiteFence.allowed(l,pos),"claim release");l.testUnloaded.add(pos.above());check(!LegacyHeartSiteFence.allowed(l,pos),"unloaded target denied");l.testUnloaded.clear();
   l.testBlockEntities.put(pos.above(),new Object());check(!LegacyHeartSiteFence.allowed(l,pos),"target BE denied");l.testBlockEntities.remove(pos.above());
   var other=new BlockState();other.type=new Object();l.testStates.put(pos.above(),other);check(!LegacyHeartSiteFence.allowed(l,pos),"target obstruction denied");
   System.out.println("LegacyHeartSiteFenceTest: PASS (actual fences; stubbed world and fake NBT)");
  }finally{NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
