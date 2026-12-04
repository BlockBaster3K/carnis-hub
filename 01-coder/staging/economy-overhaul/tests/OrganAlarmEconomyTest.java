import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;

public final class OrganAlarmEconomyTest {
 static void check(boolean v,String m){if(!v)throw new AssertionError(m);}
 public static void main(String[] args)throws Exception{
  var root=Files.createTempDirectory("organ-alarm-");
  try {
   var l=new ServerLevel(new MinecraftServer(root),"overworld");var owner=new Mob();var other=new Mob();var seed=UUID.randomUUID();var seed2=UUID.randomUUID();
   check(HiveFocusGame.infect(l,seed,owner,new BlockPos(0,64,0)) && HiveFocusGame.infect(l,seed2,other,new BlockPos(100,64,0)),"hives");
   var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(seed).plan().hive();var foreign=data.starter(seed2).plan().hive();
   var pos=new BlockPos(10,64,0);var pillar=new NervePillarBlockEntity();UUID instance=UUID.randomUUID();
   l.testStates.put(pos,ModBlocks.NERVE_PILLAR.get().defaultBlockState());l.testBlockEntities.put(pos,pillar);
   check(data.bindBlock(pos.asLong(),instance,hive,HiveOwnership.BlockKind.PILLAR)&&pillar.bindEconomicIdentity(hive,instance),"pillar bound");
   var snapshot=HiveAlarmEconomy.organSource(l,pos);
   check(snapshot!=null && snapshot.binding().hive().equals(hive) && HiveAlarmEconomy.organMatches(l,pos,snapshot),"pillar source");
   l.testUnloaded.add(pos);check(HiveAlarmEconomy.organSource(l,pos)==null,"unloaded denied");l.testUnloaded.clear();
   var replacement=new NervePillarBlockEntity();l.testBlockEntities.put(pos,replacement);check(HiveAlarmEconomy.organSource(l,pos)==null,"unbound replacement denied");
   check(replacement.bindEconomicIdentity(hive,instance),"simulate copied identity");
   check(HiveAlarmEconomy.organSource(l,pos)!=null && !HiveAlarmEconomy.organMatches(l,pos,snapshot),"same NBT on replaced BE invalidates in-flight signal");
   l.testBlockEntities.put(pos,pillar);
   var hold=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),foreign,HiveSpendJournal.Action.INFECT_BLOCK,pos.asLong(),UUID.randomUUID());
   check(data.beginSpend(hold)==HiveSpendJournal.Result.APPLIED && !HiveAlarmEconomy.organMatches(l,pos,snapshot),"claimed source frozen");
   check(data.settleSpend(hold.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED
       && HiveAlarmEconomy.organMatches(l,pos,snapshot),"claim released");
   l.testStates.put(pos,ModBlocks.STOMACH_POOL.get().defaultBlockState());check(!HiveAlarmEconomy.organMatches(l,pos,snapshot),"changed source invalidates snapshot");
   var poolPos=new BlockPos(12,64,0);var pool=new StomachPoolBlockEntity();UUID poolId=UUID.randomUUID();
   l.testStates.put(poolPos,ModBlocks.STOMACH_POOL.get().defaultBlockState());l.testBlockEntities.put(poolPos,pool);
   check(data.bindBlock(poolPos.asLong(),poolId,hive,HiveOwnership.BlockKind.DIGESTIVE_ORGAN)&&pool.bindEconomicIdentity(hive,poolId),"pool bound");
   var poolSource=HiveAlarmEconomy.organSource(l,poolPos);check(poolSource!=null&&!poolSource.maw(),"pool source");
   l.testStates.put(poolPos,ModBlocks.ABYSSAL_MAW.get().defaultBlockState());check(HiveAlarmEconomy.organSource(l,poolPos)==null,"maw state requires maw BE");
   var maw=new AbyssalMawBlockEntity();maw.bindEconomicIdentity(hive,poolId);l.testBlockEntities.put(poolPos,maw);
   check(HiveAlarmEconomy.organSource(l,poolPos)!=null && !HiveAlarmEconomy.organMatches(l,poolPos,poolSource),"pool snapshot cannot authorize maw");
   l.testStates.put(poolPos,ModBlocks.STOMACH_POOL.get().defaultBlockState());check(HiveAlarmEconomy.organSource(l,poolPos)==null,"pool state rejects maw BE");
   var bloomPos=new BlockPos(14,64,0);var bloom=new SporeBloomerBlockEntity();var bloomId=UUID.randomUUID();
   l.testStates.put(bloomPos,ModBlocks.SPORE_BLOOMER.get().defaultBlockState());l.testBlockEntities.put(bloomPos,bloom);
   check(data.bindBlock(bloomPos.asLong(),bloomId,foreign,HiveOwnership.BlockKind.BLOOMER)&&bloom.bindEconomicIdentity(foreign,bloomId),"bloomer bound");
   check(HiveAlarmEconomy.organSource(l,bloomPos).binding().hive().equals(foreign),"bloomer owner not nearest hive");
   bloom.removed=true;check(HiveAlarmEconomy.organSource(l,bloomPos)==null,"removed bloomer denied");
   System.out.println("OrganAlarmEconomyTest: PASS (stubbed physical identity, claims and NBT)");
  }finally{try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
