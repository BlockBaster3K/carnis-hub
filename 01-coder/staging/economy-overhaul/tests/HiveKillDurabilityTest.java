import com.carnis.mod.entity.HivemindLinkedMob;
import com.carnis.mod.event.HiveKillSettlement;
import com.carnis.mod.economy.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.animal.Cow;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.level.LevelEvent;
import net.minecraft.nbt.NbtIo;
import java.nio.file.Files;
import java.util.UUID;
public final class HiveKillDurabilityTest {
 static class Killer extends Mob implements HivemindLinkedMob { }
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static void register(ServerLevel l,net.minecraft.world.entity.Entity e){e.testLevel=l;l.testEntities.put(e.getUUID(),e);}
 static LivingDeathEvent event(Mob victim,Mob killer){return new LivingDeathEvent(victim,new DamageSource(killer));}
 static void end(ServerLevel l){HiveKillSettlement.onTick(new TickEvent.LevelTickEvent(l,TickEvent.Phase.END));}
 static void dead(Mob victim){victim.alive=false;victim.pose=Pose.DYING;}
 public static void main(String[]args)throws Exception {
  var root=Files.createTempDirectory("hive-kill-");
  try {
   var level=new ServerLevel(new MinecraftServer(root),"overworld");var killer=new Killer();register(level,killer);UUID seed=UUID.randomUUID();
   check(HiveFocusGame.infect(level,seed,killer,new BlockPos(0,64,0)),"registered killer");
   var data=HiveEconomyStore.attachExisting(level);UUID hive=data.starter(seed).plan().hive();var file=root.resolve("data/carnis_hive_economy_v6.dat");
   var canceled=new Cow();register(level,canceled);var ce=event(canceled,killer);ce.canceled=true;HiveKillSettlement.onDeath(ce);dead(canceled);end(level);
   check(data.preyReceipt(canceled.getUUID())==null,"cancelled event ignored");
   var survivor=new Cow();register(level,survivor);HiveKillSettlement.onDeath(event(survivor,killer));end(level);
   check(data.preyReceipt(survivor.getUUID())==null,"non-final death ignored");
   var impostor=new Killer();impostor.uuid=killer.uuid;impostor.testLevel=level;
   var id=HiveNodeIdentity.readEntity(killer.getPersistentData(),killer.getUUID());id.write(impostor.getPersistentData());
   var bad=new Cow();register(level,bad);HiveKillSettlement.onDeath(event(bad,impostor));dead(bad);end(level);
   check(data.preyReceipt(bad.getUUID())==null,"copied killer identity without live instance rejected");
   var moved=new Cow();register(level,moved);HiveKillSettlement.onDeath(event(moved,killer));dead(moved);level.testEntities.remove(moved.getUUID());end(level);
   check(data.preyReceipt(moved.getUUID())==null,"unloaded victim rejected");
   var replaced=new Cow();register(level,replaced);HiveKillSettlement.onDeath(event(replaced,killer));dead(replaced);var duplicate=new Cow();duplicate.uuid=replaced.uuid;register(level,duplicate);end(level);
   check(data.preyReceipt(replaced.getUUID())==null,"replacement victim rejected");
   var organ=new BlockPos(12,64,0);level.testBlockEntities.put(organ,new com.carnis.mod.block.entity.StomachPoolBlockEntity());
   check(BasinEconomy.registerPhysicalFromMember(level,organ,killer),"pool binding");
   var accepted=new Cow();register(level,accepted);var target=com.carnis.mod.world.DigestionSettlement.mark(level,organ,accepted);
   HiveKillSettlement.onDeath(event(accepted,killer));HiveKillSettlement.onDeath(event(accepted,killer));dead(accepted);end(level);
   var disk=HiveEconomyData.openExisting(file);check(disk.preyReceipt(accepted.getUUID()).paid()==5 && !disk.preyReceipt(accepted.getUUID()).finalized()
       && disk.available(hive)==155,"accepted kill advance durable and deduplicated");
   HiveKillSettlement.onDeath(event(accepted,killer));end(level);check(data.available(hive)==155,"replayed accepted kill not credited twice");
   check(com.carnis.mod.world.DigestionSettlement.complete(level,accepted,target,false),"pool consumes remaining yield after kill");
   disk=HiveEconomyData.openExisting(file);check(disk.preyReceipt(accepted.getUUID()).finalized() && disk.available(hive)==180,
       "kill and digestion persist one total, not two independent payouts");
   var unload=new Cow();register(level,unload);HiveKillSettlement.onDeath(event(unload,killer));dead(unload);HiveKillSettlement.onUnload(new LevelEvent.Unload(level));end(level);
   check(data.preyReceipt(unload.getUUID())==null,"unloaded level discards pending work");
   var uncertain=new Cow();register(level,uncertain);HiveKillSettlement.onDeath(event(uncertain,killer));dead(uncertain);
   NbtIo.failWrites=true;try{end(level);}finally{NbtIo.failWrites=false;}
   check(data.isWriteFailed() && data.preyReceipt(uncertain.getUUID())!=null,"write failure quarantines in-memory credit");
   var old=HiveEconomyData.openExisting(file);check(old.preyReceipt(uncertain.getUUID())==null && old.available(hive)==180,"injected pre-rename failure retains previous snapshot");
   System.out.println("HiveKillDurabilityTest: PASS (actual event; stubbed death, world and fake NBT)");
  }finally{NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
