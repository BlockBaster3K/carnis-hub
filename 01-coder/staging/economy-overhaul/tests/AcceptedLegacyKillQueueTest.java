import com.carnis.mod.event.AcceptedLegacyKillQueue;
import com.carnis.mod.economy.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.Pose;
import java.nio.file.Files;
import java.util.UUID;

public final class AcceptedLegacyKillQueueTest {
 static void check(boolean ok,String message){if(!ok)throw new AssertionError(message);}
 static void add(ServerLevel l,Mob v){v.testLevel=l;l.testEntities.put(v.getUUID(),v);}
 static void dead(Mob v){v.alive=false;v.pose=Pose.DYING;}
 public static void main(String[] args)throws Exception {
  var root=Files.createTempDirectory("legacy-kill-");
  try{
   var l=new ServerLevel(new MinecraftServer(root),"overworld");int[] credits={0};
   var saved=new Mob();add(l,saved);AcceptedLegacyKillQueue.enqueue(l,saved,()->true,()->credits[0]++);
   AcceptedLegacyKillQueue.drain(l);check(credits[0]==0,"survivor not paid");
   var wrongPose=new Mob();add(l,wrongPose);AcceptedLegacyKillQueue.enqueue(l,wrongPose,()->true,()->credits[0]++);
   wrongPose.alive=false;AcceptedLegacyKillQueue.drain(l);check(credits[0]==0,"wrong death pose denied");
   var missing=new Mob();add(l,missing);AcceptedLegacyKillQueue.enqueue(l,missing,()->true,()->credits[0]++);dead(missing);
   l.testEntities.remove(missing.getUUID());AcceptedLegacyKillQueue.drain(l);check(credits[0]==0,"unloaded victim denied");
   var replaced=new Mob();add(l,replaced);AcceptedLegacyKillQueue.enqueue(l,replaced,()->true,()->credits[0]++);dead(replaced);
   var copy=new Mob();copy.uuid=replaced.uuid;add(l,copy);AcceptedLegacyKillQueue.drain(l);check(credits[0]==0,"same UUID replacement denied");
   var moved=new Mob();add(l,moved);AcceptedLegacyKillQueue.enqueue(l,moved,()->true,()->credits[0]++);dead(moved);
   moved.testLevel=new ServerLevel(l.getServer(),"other");AcceptedLegacyKillQueue.drain(l);check(credits[0]==0,"moved victim denied");
   var ordinary=new Mob();add(l,ordinary);AcceptedLegacyKillQueue.enqueue(l,ordinary,()->true,()->credits[0]++);
   AcceptedLegacyKillQueue.enqueue(l,ordinary,()->true,()->credits[0]+=100);dead(ordinary);AcceptedLegacyKillQueue.drain(l);
   AcceptedLegacyKillQueue.enqueue(l,ordinary,()->true,()->credits[0]+=100);AcceptedLegacyKillQueue.drain(l);
   check(credits[0]==1,"duplicate observations and replay credited once");
   var uncertain=new Mob();add(l,uncertain);AcceptedLegacyKillQueue.enqueue(l,uncertain,()->true,()->{credits[0]++;throw new IllegalStateException("after payout");});
   dead(uncertain);AcceptedLegacyKillQueue.drain(l);AcceptedLegacyKillQueue.enqueue(l,uncertain,()->true,()->credits[0]+=100);
   AcceptedLegacyKillQueue.drain(l);check(credits[0]==2,"exception after attempt not retried");
   var reenter=new Mob();add(l,reenter);AcceptedLegacyKillQueue.enqueue(l,reenter,()->true,()->{
    credits[0]++;AcceptedLegacyKillQueue.enqueue(l,reenter,()->true,()->credits[0]+=100);AcceptedLegacyKillQueue.drain(l);
   });dead(reenter);AcceptedLegacyKillQueue.drain(l);check(credits[0]==3,"reentrant callback blocked");
   var stale=new Mob();add(l,stale);AcceptedLegacyKillQueue.enqueue(l,stale,()->{stale.alive=true;return true;},()->credits[0]+=100);
   dead(stale);AcceptedLegacyKillQueue.drain(l);check(credits[0]==3,"readiness callback revives victim");
   var inner=new Mob();add(l,inner);dead(inner);var nested=new Mob();add(l,nested);dead(nested);
   AcceptedLegacyKillQueue.enqueue(l,inner,()->{
    AcceptedLegacyKillQueue.enqueue(l,inner,()->true,()->credits[0]++);AcceptedLegacyKillQueue.drain(l);return true;
   },()->credits[0]+=100);
   AcceptedLegacyKillQueue.enqueue(l,nested,()->true,()->{throw new IllegalStateException("no abort of other entries");});
   AcceptedLegacyKillQueue.drain(l);check(credits[0]==4,"reentrant readiness completed only inner attempt");
   var unload=new Mob();add(l,unload);AcceptedLegacyKillQueue.enqueue(l,unload,()->true,()->credits[0]+=100);dead(unload);
   AcceptedLegacyKillQueue.unload(l);AcceptedLegacyKillQueue.drain(l);check(credits[0]==4,"unload discards pending");
   var killer=new Mob();add(l,killer);var victim=new Mob();add(l,victim);
   check(LegacyMemberFence.allowed(l,killer),"unbound legacy killer");
   AcceptedLegacyKillQueue.enqueue(l,victim,()->LegacyMemberFence.allowed(l,killer),()->credits[0]+=100);
   check(HiveFocusGame.infect(l,UUID.randomUUID(),killer,new BlockPos(0,64,0)),"killer becomes bound before tick");
   dead(victim);AcceptedLegacyKillQueue.drain(l);check(credits[0]==4,"newly bound killer cannot credit dimension wallet");
   var later=new Mob();add(l,later);AcceptedLegacyKillQueue.enqueue(l,later,()->false,()->credits[0]+=100);dead(later);AcceptedLegacyKillQueue.drain(l);
   AcceptedLegacyKillQueue.enqueue(l,later,()->true,()->credits[0]++);AcceptedLegacyKillQueue.drain(l);
   check(credits[0]==5,"readiness refusal does not mark attempted");
   System.out.println("AcceptedLegacyKillQueueTest: PASS (actual queue, stubbed death/world and simulated settlement)");
  } finally{try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception ex){throw new RuntimeException(ex);}});}}
 }
}
