import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.entity.CerebralNexusEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;

public final class HiveAlarmEconomyTest {
 static void check(boolean v,String m){if(!v)throw new AssertionError(m);}
 static final class Eye implements EconomicEye {
  HiveNodeIdentity id=HiveNodeIdentity.unboundBlock(); boolean removed;
  public boolean economicEyeRemoved(){return removed;}
  public boolean economicIdentityValid(){return id.isValid();}
  public UUID economicHiveId(){return id.hive();}
  public UUID economicInstanceId(){return id.instance();}
  public boolean bindEconomicIdentity(UUID h,UUID i){return id.bind(h,i);}
 }
 public static void main(String[] args)throws Exception{
  var root=Files.createTempDirectory("alarm-economy-");
  try {
   var l=new ServerLevel(new MinecraftServer(root),"overworld");var a=new Mob();var b=new Mob();UUID seed=UUID.randomUUID(),other=UUID.randomUUID();
   check(HiveFocusGame.infect(l,seed,a,new BlockPos(0,64,0))&&HiveFocusGame.infect(l,other,b,new BlockPos(100,64,0)),"two hives");
   var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(seed).plan().hive();var foreign=data.starter(other).plan().hive();
   check(hive.equals(HiveAlarmEconomy.member(l,a))&&foreign.equals(HiveAlarmEconomy.member(l,b)),"member owner");
   check(HiveAlarmEconomy.member(l,new Mob())==null,"unbound member denied");a.removed=true;check(HiveAlarmEconomy.member(l,a)==null,"dead member denied");a.removed=false;
   var eyePos=new BlockPos(4,64,0);var eye=new Eye();l.testStates.put(eyePos,ModBlocks.HIVE_EYE.get().defaultBlockState());l.testBlockEntities.put(eyePos,eye);
   check(EyeEconomy.bindFromMember(l,eyePos,a),"eye bound");var binding=EyeEconomy.binding(l,eyePos);
   check(HiveAlarmEconomy.eyeMatches(l,eyePos,hive,binding.instance()),"physical eye matched");
   check(!HiveAlarmEconomy.eyeMatches(l,eyePos,foreign,binding.instance())&&!HiveAlarmEconomy.eyeMatches(l,eyePos,hive,UUID.randomUUID()),"foreign or replaced instance denied");
   var wrong=new Mob();int entries=data.spendEntries().size();
   check(EyeEconomy.reinforce(l,eyePos,wrong,HiveSpendJournal.Action.REINFORCEMENT_LIGHT,foreign,binding.instance()) == EyeEconomy.ReinforcementResult.UNCERTAIN
       && data.spendEntries().size()==entries && data.entity(wrong.getUUID())==null,"mismatched expected eye no hold or spawn");
   var child=new Mob();long before=data.available(hive);
   check(EyeEconomy.reinforce(l,eyePos,child,HiveSpendJournal.Action.REINFORCEMENT_LIGHT,hive,binding.instance()) == EyeEconomy.ReinforcementResult.SPAWNED
       && data.available(hive)==before-25 && hive.equals(HiveAlarmEconomy.member(l,child)),"pinned eye pays and binds child");
   var afterPrepare=new Mob();long beforeInvalid=data.available(hive);int[] calls={0};
   check(EyeEconomy.reinforce(l,eyePos,afterPrepare,HiveSpendJournal.Action.REINFORCEMENT_LIGHT,hive,binding.instance(),()->++calls[0]<2) == EyeEconomy.ReinforcementResult.SKIPPED
       && data.available(hive)==beforeInvalid && data.held(hive)==0 && data.entity(afterPrepare.getUUID())==null,"source invalid after prepare refunds before bind");
   var afterBind=new Mob();calls[0]=0;
   check(EyeEconomy.reinforce(l,eyePos,afterBind,HiveSpendJournal.Action.REINFORCEMENT_LIGHT,hive,binding.instance(),()->++calls[0]<3) == EyeEconomy.ReinforcementResult.SKIPPED
       && data.available(hive)==beforeInvalid && data.held(hive)==0 && data.entity(afterBind.getUUID())==null && !l.testPopulation.contains(afterBind),"source invalid after bind unbinds and refunds before insertion");
   l.testBlockEntities.put(eyePos,new Eye());check(!HiveAlarmEconomy.eyeMatches(l,eyePos,hive,binding.instance()),"replacement eye refused");l.testBlockEntities.put(eyePos,eye);
   l.testUnloaded.add(eyePos);check(!HiveAlarmEconomy.eyeMatches(l,eyePos,hive,binding.instance()),"unloaded eye refused");l.testUnloaded.clear();
   var hp=new BlockPos(8,64,0);var heart=new PulsingHeartBlockEntity(hp);l.testStates.put(hp,ModBlocks.PULSING_HEART.get().defaultBlockState());l.testBlockEntities.put(hp,heart);
   check(HiveFocusGame.mature(l,a,heart) && hive.equals(HiveAlarmEconomy.heart(l,heart)),"registered physical heart");
   var impostor=new PulsingHeartBlockEntity(hp);impostor.hive=heart.hive;impostor.instance=heart.instance;
   check(HiveAlarmEconomy.heart(l,impostor)==null,"only exact loaded heart");
   l.testUnloaded.add(hp);check(HiveAlarmEconomy.heart(l,heart)==null,"unloaded heart denied");l.testUnloaded.clear();
   var n=new CerebralNexusEntity();n.hive=hive;l.testEntities.put(n.getUUID(),n);
   check(data.bindEntity(n.getUUID(),hive,HiveOwnership.EntityKind.NEXUS) && hive.equals(HiveAlarmEconomy.nexus(l,n)),"registered living nexus");
   var copied=new CerebralNexusEntity();copied.uuid=n.uuid;copied.hive=hive;
   check(HiveAlarmEconomy.nexus(l,copied)==null,"not live entity instance");n.identityValid=false;check(HiveAlarmEconomy.nexus(l,n)==null,"corrupt nexus denied");
   l.testSpawn=true;l.testSpawnThrowsAfter=true;var uncertain=new Mob();
   check(EyeEconomy.reinforce(l,eyePos,uncertain,HiveSpendJournal.Action.REINFORCEMENT_HEAVY,hive,binding.instance())
       == EyeEconomy.ReinforcementResult.UNCERTAIN, "after-insertion exception is uncertain");
   check(l.testPopulation.contains(uncertain) && uncertain.isAlive() && data.held(hive)==35
       && hive.equals(HiveAlarmEconomy.member(l,uncertain)),"after-insertion exception keeps child, identity and hold");
   var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
   check(disk.held(hive)==35 && disk.claimsSpendPosition(eyePos.asLong()),"alarm-style hold restored after reload");
   System.out.println("HiveAlarmEconomyTest: PASS (stubbed sources, eyes, members and fake NBT)");
  }finally{try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
