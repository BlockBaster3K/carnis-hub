import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.Permission;
import net.minecraft.nbt.NbtIo;
import java.util.UUID;

@SuppressWarnings({"deprecation", "removal"})
public final class EyeReinforcementSafetyTest {
 static void check(boolean b,String message){if(!b)throw new AssertionError(message);}
 static final class Eye implements EconomicEye {
  HiveNodeIdentity id=HiveNodeIdentity.unboundBlock();
  public boolean economicEyeRemoved(){return false;}
  public boolean economicIdentityValid(){return id.isValid();}
  public UUID economicHiveId(){return id.hive();}
  public UUID economicInstanceId(){return id.instance();}
  public boolean bindEconomicIdentity(UUID h, UUID i){return id.bind(h,i);}
 }
 static void scenario(int mode) throws Exception {
  var root=Files.createTempDirectory("eye-insertion-");
  try {
   var l=new ServerLevel(new MinecraftServer(root),"overworld");var parent=new Mob();var seed=UUID.randomUUID();
   check(HiveFocusGame.infect(l,seed,parent,new BlockPos(0,64,0)),"parent");
   var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(seed).plan().hive();var p=new BlockPos(5,64,0);
   l.testStates.put(p,ModBlocks.HIVE_EYE.get().defaultBlockState());l.testBlockEntities.put(p,new Eye());
   check(EyeEconomy.bindFromMember(l,p,parent),"eye");long before=data.available(hive);
   var child=new Mob(); var nested=new Mob();int[] nestedOutcome={0};
   SecurityManager previous=System.getSecurityManager(); Path dir=root.resolve("data").toAbsolutePath();
   l.testSpawnHook=()->{
    try {
     var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
     check(disk.held(hive)==25 && disk.entity(child.getUUID())!=null,"hold and child index flushed before callbacks");
    }catch(Exception e){throw new RuntimeException(e);}
    l.testSpawnHook=null;
    check(EyeEconomy.reinforce(l,p,nested,HiveSpendJournal.Action.REINFORCEMENT_LIGHT)==EyeEconomy.ReinforcementResult.SKIPPED,"reentrant attempt blocked by held eye position");
    nestedOutcome[0]++;
    if(mode==3) NbtIo.failWrites=true;
    if(mode==4) System.setSecurityManager(new SecurityManager(){@Override public void checkPermission(Permission permission){}
      @Override public void checkRead(String path){if(Path.of(path).toAbsolutePath().normalize().equals(dir))throw new SecurityException("after atomic move");}});
   };
   if(mode==0)l.testSpawn=false;
   if(mode==1)l.testSpawnFalseAfter=true;
   if(mode==2)l.testSpawnThrowsAfter=true;
   if(mode==5)l.testSpawnAfterHook=child::discard;
   if(mode==6)l.testSpawnAfterHook=()->check(data.removeEntity(child.getUUID(),hive),"callback changed child binding");
   EyeEconomy.ReinforcementResult result;
   try { result=EyeEconomy.reinforce(l,p,child,HiveSpendJournal.Action.REINFORCEMENT_LIGHT); }
   finally {NbtIo.failWrites=false;System.setSecurityManager(previous);}
   check(result==EyeEconomy.ReinforcementResult.UNCERTAIN,"false or exception is uncertain: "+mode);
   check(nestedOutcome[0]==1 && child.isAlive()==(mode!=5) && data.available(hive)==before-25,"no automatic rollback or refund: "+mode);
   if(mode<3 || mode>=5) check(data.held(hive)==25 && (mode==6 || hive.equals(HiveFocusGame.memberHive(l,child))),"uncertain hold retained: "+mode);
   else check(data.isWriteFailed(),"settlement write failure quarantines instance: "+mode);
   check(l.testPopulation.contains(child)==(mode!=0),"simulated insertion side effect: "+mode);
   var pending=data.spendEntries().stream().filter(e->child.getUUID().equals(e.plan().targetInstance())).findFirst().orElseThrow();
   var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
   check(disk.entity(child.getUUID())!=null,"child identity survives journal reload: "+mode);
   if(mode!=4) check(disk.spend(pending.plan().transaction()).state()==HiveSpendJournal.State.HELD
       && disk.claimsSpendPosition(p.asLong()),"hold survives journal reload: "+mode);
   else check(disk.spend(pending.plan().transaction()).state()==HiveSpendJournal.State.COMMITTED
       && !disk.claimsSpendPosition(p.asLong()),"post-rename exception can already publish commit");
   l.testSpawn=true;l.testSpawnFalseAfter=false;l.testSpawnThrowsAfter=false;l.testSpawnAfterHook=null;
   var retry=EyeEconomy.reinforce(l,p,new Mob(),HiveSpendJournal.Action.REINFORCEMENT_LIGHT);
   check(retry==(mode==3 || mode==4 ? EyeEconomy.ReinforcementResult.UNCERTAIN : EyeEconomy.ReinforcementResult.SKIPPED),"retry blocked or quarantined: "+mode);
  } finally {try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
 static void sourceMutatesChild(int which) throws Exception {
  var root=Files.createTempDirectory("eye-source-callback-");
  try {
   var l=new ServerLevel(new MinecraftServer(root),"overworld");var parent=new Mob();var seed=UUID.randomUUID();
   check(HiveFocusGame.infect(l,seed,parent,new BlockPos(0,64,0)),"parent");
   var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(seed).plan().hive();var p=new BlockPos(5,64,0);
   l.testStates.put(p,ModBlocks.HIVE_EYE.get().defaultBlockState());l.testBlockEntities.put(p,new Eye());
   check(EyeEconomy.bindFromMember(l,p,parent),"eye");var eye=EyeEconomy.binding(l,p);var child=new Mob();int[] calls={0};
   var outcome=EyeEconomy.reinforce(l,p,child,HiveSpendJournal.Action.REINFORCEMENT_LIGHT,hive,eye.instance(),()->{
    if(++calls[0]==which){ l.addFreshEntity(child); return false; } return true;
   });
   check(outcome==EyeEconomy.ReinforcementResult.UNCERTAIN && child.isAlive() && l.testPopulation.contains(child),"callback-inserted child is never discarded: "+which);
   check(data.held(hive)==(which==1?0:25),"no unsafe refund after callback changed child: "+which);
   check((data.entity(child.getUUID())!=null)==(which==3),"do not remove binding after callback insertion: "+which);
  } finally {try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
 static void bindFlushFailure() throws Exception {
  var root=Files.createTempDirectory("eye-bind-flush-");
  try {
   var l=new ServerLevel(new MinecraftServer(root),"overworld");var parent=new Mob();var seed=UUID.randomUUID();
   check(HiveFocusGame.infect(l,seed,parent,new BlockPos(0,64,0)),"parent");
   var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(seed).plan().hive();var p=new BlockPos(5,64,0);
   l.testStates.put(p,ModBlocks.HIVE_EYE.get().defaultBlockState());l.testBlockEntities.put(p,new Eye());
   check(EyeEconomy.bindFromMember(l,p,parent),"eye");var eye=EyeEconomy.binding(l,p);var child=new Mob();int[] calls={0};
   EyeEconomy.ReinforcementResult outcome;
   try {outcome=EyeEconomy.reinforce(l,p,child,HiveSpendJournal.Action.REINFORCEMENT_LIGHT,hive,eye.instance(),()->{if(++calls[0]==2)NbtIo.failWrites=true;return true;});}
   finally {NbtIo.failWrites=false;}
   check(outcome==EyeEconomy.ReinforcementResult.UNCERTAIN && l.testSpawns==0 && child.isAlive() && data.isWriteFailed(),"failed binding flush does not insert or clean up");
   var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
   check(disk.held(hive)==25 && disk.claimsSpendPosition(p.asLong()) && disk.entity(child.getUUID())==null,"pre-bind disk hold retained despite failed binding snapshot");
  } finally {NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
 public static void main(String[] args)throws Exception{
  for(int i=0;i<7;i++)scenario(i);
  bindFlushFailure();
  for(int i=1;i<=3;i++)sourceMutatesChild(i);
  System.out.println("EyeReinforcementSafetyTest: PASS (actual helper, fake NBT and simulated insertion callbacks)");
 }
}
