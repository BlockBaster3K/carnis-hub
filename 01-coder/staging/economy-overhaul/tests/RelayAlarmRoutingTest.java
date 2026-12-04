import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.event.level.ExplosionEvent;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.economy.HiveOwnership.BlockBinding;
import com.carnis.mod.event.HiveRelayAlarm;
import com.carnis.mod.init.ModBlocks;
public final class RelayAlarmRoutingTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static Player attacker(ServerLevel l){var p=new Player();p.world=l;return p;}
 static void click(ServerLevel l,BlockPos p){HiveRelayAlarm.start(new PlayerInteractEvent.LeftClickBlock(l,p,attacker(l)));}
 static void heart(ServerLevel l,BlockPos p,UUID h){l.hearts.add(p);l.states.put(p,new BlockState(ModBlocks.PULSING_HEART.get()));l.bes.put(p,new PulsingHeartBlockEntity(p,h));}
 static void eye(ServerLevel l,BlockPos p,UUID h,BlockPos parent){l.eyePositions.add(p);l.states.put(p,new BlockState(ModBlocks.HIVE_EYE.get()));l.eyes.put(p,new BlockBinding(p.asLong(),UUID.randomUUID(),h));l.links.put(p,parent);}
 static void organ(ServerLevel l,BlockPos p,UUID h){l.states.put(p,new BlockState(ModBlocks.NERVE_PILLAR.get()));l.organs.put(p,new BlockBinding(p.asLong(),UUID.randomUUID(),h));l.bes.put(p,new Object());}
 public static void main(String[] args){
  var l=new ServerLevel();UUID owner=UUID.randomUUID(),foreign=UUID.randomUUID();var source=new BlockPos(0,64,0);
  var bad=new BlockPos(1,64,0);var first=new BlockPos(2,64,0);var good=new BlockPos(5,64,0);var foreignEye=new BlockPos(1,64,1);var ownedEye=new BlockPos(6,64,0);
  organ(l,source,owner);heart(l,bad,foreign);heart(l,first,owner);heart(l,good,owner);eye(l,foreignEye,foreign,bad);eye(l,ownedEye,owner,good);
  click(l,source);check(l.spawns==4,"skip foreign heart and own heart without linked eye; use later owned heart");
  var group=new ServerLevel();var groupPos=new BlockPos(0,64,0);var groupHeart=new BlockPos(4,64,0);var groupEye=new BlockPos(5,64,0);
  organ(group,groupPos,owner);heart(group,groupHeart,owner);eye(group,groupEye,owner,groupHeart);
  var ownMob=new com.carnis.mod.entity.InfectedZombieEntity();ownMob.owner=owner;
  var foreignMob=new com.carnis.mod.entity.InfectedZombieEntity();foreignMob.owner=foreign;
  group.population.add(ownMob);group.population.add(foreignMob);click(group,groupPos);
  check(group.orders.contains(ownMob)&&!group.orders.contains(foreignMob)&&group.spawns==3,"only own defender ordered; foreign defender counts toward shared cap");
  var changed=new ServerLevel();var o=new BlockPos(0,64,0);var h=new BlockPos(4,64,0);var e=new BlockPos(5,64,0);
  organ(changed,o,owner);heart(changed,h,owner);eye(changed,e,owner,h);changed.finalizeHook=()->changed.organs.remove(o);
  click(changed,o);check(changed.spawns==0,"source removed during finalize prevents spawn");
  var disconnected=new ServerLevel();organ(disconnected,o,owner);heart(disconnected,h,owner);eye(disconnected,e,owner,h);
  disconnected.finalizeHook=()->disconnected.links.remove(e);
  click(disconnected,o);check(disconnected.spawns==0,"severed relay during finalize prevents spawn");
  var dedup=new ServerLevel();organ(dedup,o,owner);heart(dedup,h,owner);eye(dedup,e,owner,h);var player=attacker(dedup);
  HiveRelayAlarm.start(new PlayerInteractEvent.LeftClickBlock(dedup,o,player));dedup.time+=9;
  HiveRelayAlarm.broken(new net.minecraftforge.event.level.BlockEvent.BreakEvent(dedup,dedup.getBlockState(o),player,o));
  check(dedup.spawns==4,"same block START/BREAK emits one signal within 200 ticks");
  dedup.time+=9;HiveRelayAlarm.start(new PlayerInteractEvent.LeftClickBlock(dedup,o,player));dedup.time+=9;
  organ(dedup,o,owner);
  HiveRelayAlarm.broken(new net.minecraftforge.event.level.BlockEvent.BreakEvent(dedup,dedup.getBlockState(o),player,o));
  check(dedup.spawns==12,"replacement block does not inherit START dedup");
  var retry=new ServerLevel();heart(retry,h,owner);eye(retry,e,owner,h);retry.states.put(o,new BlockState(ModBlocks.NERVE_PILLAR.get()));var p2=attacker(retry);
  HiveRelayAlarm.start(new PlayerInteractEvent.LeftClickBlock(retry,o,p2));organ(retry,o,owner);retry.time+=9;
  HiveRelayAlarm.broken(new net.minecraftforge.event.level.BlockEvent.BreakEvent(retry,retry.getBlockState(o),p2,o));
  check(retry.spawns==4,"failed START cannot suppress verified BREAK");
  var blast=new ServerLevel();organ(blast,o,owner);heart(blast,h,owner);eye(blast,e,owner,h);
  var unsupported=new BlockPos(-1,64,0);blast.states.put(unsupported,new BlockState(ModBlocks.FLESH_BULB.get()));
  HiveRelayAlarm.explosion(new ExplosionEvent.Detonate(blast,attacker(blast),List.of(unsupported,o)));
  check(blast.spawns==4,"explosion skips unsupported target and signals exactly once");
  var unowned=new ServerLevel();unowned.states.put(o,new BlockState(ModBlocks.NERVE_PILLAR.get()));heart(unowned,h,owner);eye(unowned,e,owner,h);
  click(unowned,o);check(unowned.spawns==0,"unproved organ cannot acquire a nearby owner");
  var uncertain=new ServerLevel();organ(uncertain,o,owner);heart(uncertain,h,owner);eye(uncertain,e,owner,h);uncertain.uncertain=true;
  click(uncertain,o);check(uncertain.attempts==1 && uncertain.throttled==1 && uncertain.lastChild!=null && !uncertain.lastChild.discarded && uncertain.orders.isEmpty(),"uncertain insertion stops alarm without discarding or ordering child");
  var throwing=new ServerLevel();organ(throwing,o,owner);heart(throwing,h,owner);eye(throwing,e,owner,h);throwing.throwSpawn=true;
  click(throwing,o);check(throwing.attempts==1 && throwing.throttled==1 && throwing.lastChild!=null && !throwing.lastChild.discarded && throwing.orders.isEmpty(),"exception stops alarm without discarding child");
  System.out.println("RelayAlarmRoutingTest: PASS (actual event with simulated network and callbacks)");
 }
}
