import com.carnis.mod.economy.*;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;

public final class TendrilInoculationTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static Mob spawn(ServerLevel l){var m=new Mob();m.testLevel=l;l.testEntities.put(m.getUUID(),m);return m;}
 static boolean infected(Mob h){return h.getPersistentData().getBoolean("test-infected");}
 static boolean infect(ServerLevel l,Mob t,Mob h){return TendrilInoculation.begin(l,t,h,()->h.getPersistentData().putBoolean("test-infected",true),()->infected(h));}
 public static void main(String[] args)throws Exception{
  var root=Files.createTempDirectory("tendril-handoff-");
  try{
   var server=new MinecraftServer(root);var l=new ServerLevel(server,"success");
   var natural=spawn(l);var seed=UUID.randomUUID();natural.getPersistentData().putUUID(HiveFocusGame.NATURAL_SOURCE,seed);
   var host=spawn(l);check(infect(l,natural,host),"natural focus and host infection");
   var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(seed).plan().hive();
   check(infected(host) && !TendrilInoculation.unresolved(host) && hive.equals(HiveFocusGame.memberHive(l,host))
       && data.available(hive)==150,"natural grant and exact host binding");
   var sibling=spawn(l);sibling.getPersistentData().putUUID(HiveFocusGame.NATURAL_SOURCE,seed);var host2=spawn(l);
   check(infect(l,sibling,host2) && hive.equals(HiveFocusGame.memberHive(l,host2)) && data.available(hive)==150,"group no duplicate grant");
   var bound=spawn(l);check(HiveFocusGame.bindProduced(l,hive,bound),"bound tendril");var host3=spawn(l);
   check(infect(l,bound,host3) && hive.equals(HiveFocusGame.memberHive(l,host3)),"bound inheritance");
   var legacy=spawn(l);var plain=spawn(l);check(infect(l,legacy,plain) && LegacyMemberFence.allowed(l,plain),"genuine legacy still works");
   var recursive=spawn(l);var rt=spawn(l);int[] calls={0};
   check(TendrilInoculation.begin(l,rt,recursive,()->{calls[0]++;check(!infect(l,rt,recursive),"reentrant host is fenced");recursive.getPersistentData().putBoolean("test-infected",true);},()->infected(recursive)) && calls[0]==1,"reentrant callback guarded");
   var stale=spawn(l);check(HiveFocusGame.bindProduced(l,hive,stale),"registered stale member");stale.getPersistentData().remove("carnis:economy_hive");
   var deny=spawn(l);check(!LegacyMemberFence.allowed(l,stale) && !infect(l,stale,deny) && !infected(deny),"indexed source with missing identity cannot infect as legacy");
   var unindexed=spawn(l);var tx=UUID.randomUUID();var build=new HiveSpendJournal.Plan(tx,hive,HiveSpendJournal.Action.BUILD_BULB,5,
        new BlockPos(9,64,0).asLong(),tx,unindexed.blockPosition().asLong(),unindexed.getUUID());
   check(data.beginSpend(build)==HiveSpendJournal.Result.APPLIED && !LegacyMemberFence.allowed(l,unindexed),"consumed builder denied even without index");
   var lost=spawn(l);var lt=spawn(l);check(!TendrilInoculation.begin(l,lt,lost,()->lost.getPersistentData().putBoolean("test-infected",true),()->false)
       && TendrilInoculation.unresolved(lost) && !LegacyMemberFence.allowed(l,lost),"unconfirmed inoculation remains fenced");
   var swap=spawn(l);var attacker=spawn(l);var other=new Mob();other.uuid=swap.uuid;other.testLevel=l;
   check(!TendrilInoculation.begin(l,attacker,swap,()->{swap.getPersistentData().putBoolean("test-infected",true);l.testEntities.put(other.uuid,other);},()->infected(swap))
       && TendrilInoculation.unresolved(swap),"replaced host remains unresolved");
   var invalid=spawn(l);invalid.testLevel=null;check(!infect(l,legacy,invalid),"not loaded in level refused");
   var fresh=new ServerLevel(server,"write-failure");var nt=spawn(fresh);var ns=UUID.randomUUID();nt.getPersistentData().putUUID(HiveFocusGame.NATURAL_SOURCE,ns);var nh=spawn(fresh);
   NbtIo.failWrites=true;try{check(!infect(fresh,nt,nh) && infected(nh) && TendrilInoculation.unresolved(nh),"failed focus write cannot become legacy infection");}finally{NbtIo.failWrites=false;}
   check(!LegacyMemberFence.allowed(fresh,nh),"quarantined or unresolved host fenced");
   var throwing=spawn(l);var tt=spawn(l);
   check(!TendrilInoculation.begin(l,tt,throwing,()->{throw new IllegalStateException("injected callback");},()->true)
       && TendrilInoculation.unresolved(throwing),"callback exception fenced");
   System.out.println("TendrilInoculationTest: PASS (actual handoff and ledger; stubbed callbacks, world and fake NBT)");
  }finally{NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
