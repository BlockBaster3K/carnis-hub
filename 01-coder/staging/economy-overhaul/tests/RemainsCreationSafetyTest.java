import com.carnis.mod.ecology.RemainsEvents;
import com.carnis.mod.entity.HivemindLinkedMob;
import com.carnis.mod.block.entity.BiomassRemainsBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.animal.Cow;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.ForgeEventFactory;
import java.nio.file.Files;

public final class RemainsCreationSafetyTest {
 static class Killer extends Mob implements HivemindLinkedMob { }
 static void check(boolean b, String m) { if (!b) throw new AssertionError(m); }
 static void register(ServerLevel l, net.minecraft.world.entity.Entity e) { e.testLevel=l; l.testEntities.put(e.getUUID(), e); }
 static LivingDeathEvent event(Mob v, Mob k) { return new LivingDeathEvent(v,new DamageSource(k)); }
 static void dead(Mob v) { v.alive=false; v.pose=Pose.DYING; }
 static void end(ServerLevel l) { RemainsEvents.onLevelTick(new TickEvent.LevelTickEvent(l,TickEvent.Phase.END)); }
 static ServerLevel world(MinecraftServer s,String n) { return new ServerLevel(s,n); }
 public static void main(String[] args) throws Exception {
  var root=Files.createTempDirectory("remains-create-");
  try {
   var server=new MinecraftServer(root);
   var a=world(server,"a"); var k=new Killer(); var v=new Cow(); register(a,k); register(a,v);
   RemainsEvents.onDeath(event(v,k)); dead(v); end(a);
   var pos=v.blockPosition(); var remains=(BiomassRemainsBlockEntity)a.getBlockEntity(pos);
   check(remains!=null && v.getUUID().equals(remains.prey()),"normal accepted death marks provenance");
   RemainsEvents.onDeath(event(v,k)); end(a); check(a.testSetCalls==1,"replayed event cannot place twice");

   // A blocked death column can fall back to an empty neighbouring cell, but
   // a blocked column must not be replaced and provenance must still match.
   var near=world(server,"near"); k=new Killer(); v=new Cow(); register(near,k); register(near,v);
   for (int dy : new int[]{0,-1,1}) { var solid=new net.minecraft.world.level.block.state.BlockState(); solid.solid=true; solid.type=new Object(); near.testStates.put(pos.offset(0,dy,0),solid); }
   RemainsEvents.onDeath(event(v,k)); dead(v); end(near);
   var adjacent=pos.offset(1,0,0); var nearbyRemains=(BiomassRemainsBlockEntity)near.getBlockEntity(adjacent);
   check(nearbyRemains!=null && v.getUUID().equals(nearbyRemains.prey()),"safe neighbouring remains preserve provenance");
   check(near.getBlockEntity(pos)==null && near.testStates.get(pos).solid,"occupied victim cell remains untouched");

   var sealed=world(server,"sealed"); k=new Killer(); v=new Cow(); register(sealed,k); register(sealed,v);
   for(int x=-1;x<=1;x++) for(int z=-1;z<=1;z++) for(int dy : new int[]{0,-1,1}) {
    var solid=new net.minecraft.world.level.block.state.BlockState(); solid.type=new Object(); sealed.testStates.put(pos.offset(x,dy,z),solid);
   }
   RemainsEvents.onDeath(event(v,k)); dead(v); end(sealed);
   check(sealed.testSetCalls==0,"sealed neighbourhood is not overwritten");

   var unloaded=world(server,"unloaded-candidates"); k=new Killer(); v=new Cow(); register(unloaded,k); register(unloaded,v);
   for(int x=-1;x<=1;x++) for(int z=-1;z<=1;z++) for(int dy : new int[]{0,-1,1}) unloaded.testUnloaded.add(pos.offset(x,dy,z));
   RemainsEvents.onDeath(event(v,k)); dead(v); end(unloaded);
   check(unloaded.testSetCalls==0,"unloaded candidates are not written");

   var b=world(server,"b"); k=new Killer(); v=new Cow(); register(b,k); register(b,v);
   RemainsEvents.onDeath(event(v,k)); dead(v); var replacement=new Cow(); replacement.uuid=v.uuid; register(b,replacement); end(b);
   check(b.testSetCalls==0,"replaced victim rejected at tick end");

   var c=world(server,"c"); k=new Killer(); v=new Cow(); register(c,k); register(c,v);
   var fake=new Killer(); fake.uuid=k.uuid; fake.testLevel=c;
   RemainsEvents.onDeath(event(v,fake)); dead(v); end(c); check(c.testSetCalls==0,"unregistered killer rejected");

   var d=world(server,"d"); k=new Killer(); v=new Cow(); register(d,k); register(d,v);
   RemainsEvents.onDeath(event(v,k)); dead(v); final var revived=v;
   ForgeEventFactory.testMobGriefingHook=()->{revived.alive=true; revived.pose=Pose.STANDING;};
   end(d); ForgeEventFactory.testMobGriefingHook=null;
   check(d.testSetCalls==0,"grief hook revival rejected before placement");

   var e=world(server,"e"); k=new Killer(); v=new Cow(); register(e,k); register(e,v);
   RemainsEvents.onDeath(event(v,k)); dead(v); final var moved=v;
   e.testSetHook=()->{moved.testPos=new BlockPos(4,64,0);}; end(e);
   remains=(BiomassRemainsBlockEntity)e.getBlockEntity(new BlockPos(0,64,0));
   check(e.testSetCalls==1 && remains!=null && remains.prey()==null && e.testSpawns==0,"movement during placement leaves no payable provenance");

   var f=world(server,"f"); k=new Killer(); v=new Cow(); register(f,k); register(f,v);
   RemainsEvents.onDeath(event(v,k)); dead(v); final var swapped=v;
   f.testSetHook=()->{var other=new Cow(); other.uuid=swapped.uuid; register(f,other);}; end(f);
   remains=(BiomassRemainsBlockEntity)f.getBlockEntity(pos);
   check(remains!=null && remains.prey()==null,"victim replacement during placement rejected");

   var g=world(server,"g"); k=new Killer(); v=new Cow(); register(g,k); register(g,v);
   var ev=event(v,k); RemainsEvents.onDeath(ev); dead(v);
   g.testSetHook=()->{RemainsEvents.onDeath(ev); end(g);}; end(g);
   check(g.testSetCalls==1 && ((BiomassRemainsBlockEntity)g.getBlockEntity(pos)).prey()!=null,"reentrant callback reserved before placement");

   var h=world(server,"h"); k=new Killer(); v=new Cow(); register(h,k); register(h,v); var fail=event(v,k);
   RemainsEvents.onDeath(fail); dead(v); h.testSetBlockSucceeds=false; end(h);
   h.testSetBlockSucceeds=true; RemainsEvents.onDeath(fail); end(h);
   check(h.testSetCalls==1 && h.getBlockEntity(pos)==null,"uncertain placement not automatically retried");
   var i=world(server,"i"); k=new Killer(); v=new Cow(); register(i,k); register(i,v); var ex=event(v,k);
   RemainsEvents.onDeath(ex); dead(v); i.testSetThrowsAfter=true; end(i);
   remains=(BiomassRemainsBlockEntity)i.getBlockEntity(pos);
   check(remains!=null && remains.prey()==null,"throw after placement does not attach provenance");
   i.testSetThrowsAfter=false; RemainsEvents.onDeath(ex); end(i); check(i.testSetCalls==1,"throwing placement not replayed");

   var j=world(server,"j"); k=new Killer(); v=new Cow(); register(j,k); register(j,v);
   RemainsEvents.onDeath(event(v,k)); dead(v); j.testSetHook=()->{j.testStates.put(pos,new net.minecraft.world.level.block.state.BlockState());}; end(j);
   remains=(BiomassRemainsBlockEntity)j.getBlockEntity(pos);
   check(remains!=null && remains.prey()==null,"replaced block not given provenance");
   var t=world(server,"t"); k=new Killer(); v=new Cow(); register(t,k); register(t,v); var cancelled=event(v,k);
   cancelled.canceled=true; RemainsEvents.onDeath(cancelled); dead(v); end(t); check(t.testSetCalls==0,"cancelled death ignored");

   var u=world(server,"u"); k=new Killer(); v=new Cow(); register(u,k); register(u,v);
   RemainsEvents.onDeath(event(v,k)); dead(v); u.testEntities.remove(v.getUUID()); end(u);
   check(u.testSetCalls==0,"unloaded victim rejected");
   var r=world(server,"uncertain-origin"); k=new Killer(); v=new Cow(); register(r,k); register(r,v); final var uncertainVictim=v;
   check(!com.carnis.mod.economy.TendrilInoculation.begin(r,k,v,()->uncertainVictim.getPersistentData().putBoolean("infected",true),()->false),"inoculation not confirmed");
   v.getPersistentData().putBoolean(com.carnis.mod.event.InfectionHandler.TENDRIL_INFECTED,true);
   RemainsEvents.onDeath(event(v,k)); dead(v); end(r);
   check(r.testSetCalls==1 && r.testSpawns==0,"unresolved infection cannot produce unbound maggots");

   var q=world(server,"legacy-origin"); k=new Killer(); v=new Cow(); register(q,k); register(q,v);
   v.getPersistentData().putBoolean(com.carnis.mod.event.InfectionHandler.TENDRIL_INFECTED,true);
   RemainsEvents.onDeath(event(v,k)); dead(v); end(q);
   check(q.testSpawns>=2 && q.testSpawns<=3,"confirmed legacy infection retains maggot births");
   System.out.println("RemainsCreationSafetyTest: PASS (actual event; stubbed world, callbacks and provenance)");
  } finally {
   ForgeEventFactory.testMobGriefingHook=null;
   try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}
  }
 }
}
