import com.carnis.mod.event.LegacyKillSettlement;
import com.carnis.mod.economy.HiveFocusGame;
import com.carnis.mod.entity.HivemindLinkedMob;
import com.carnis.mod.entity.BiomassValued;
import com.carnis.mod.world.CarnisWorldData;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.entity.animal.Cow;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import java.nio.file.Files;
import java.util.UUID;

public final class LegacyKillSettlementTest {
 static class Killer extends Mob implements HivemindLinkedMob { }
 static class TameKiller extends TamableAnimal implements HivemindLinkedMob { }
 static class Valued extends Mob implements BiomassValued { public long getBiomassValue(){return 37;} }
 static void check(boolean b,String message){if(!b)throw new AssertionError(message);}
 static <T extends Entity> T add(ServerLevel l,T e){e.testLevel=l;l.testEntities.put(e.getUUID(),e);return e;}
 static LivingDeathEvent death(LivingEntity victim,Entity killer){return new LivingDeathEvent(victim,new DamageSource(killer));}
 static void die(LivingEntity e){e.alive=false;e.pose=Pose.DYING;}
 static void end(ServerLevel l){LegacyKillSettlement.onLevelTick(new TickEvent.LevelTickEvent(l,TickEvent.Phase.END));}
 public static void main(String[]args)throws Exception{
  var root=Files.createTempDirectory("legacy-kill-event-");
  try{
   var l=new ServerLevel(new MinecraftServer(root),"overworld");var player=add(l,new ServerPlayer(new BlockPos(0,64,0)));
   l.getServer().testPlayerList.players.put(player.getUUID(),player);var old=CarnisWorldData.get(l);
   var v=add(l,new Cow());player.infection=1;
   var cancelled=death(v,player);cancelled.canceled=true;LegacyKillSettlement.onLivingDeath(cancelled);die(v);end(l);
   check(player.biomass.getBiomassPoints()==0,"cancelled death ignored");
   v=add(l,new Cow());LegacyKillSettlement.onLivingDeath(death(v,player));end(l);
   check(player.biomass.getBiomassPoints()==0,"later cancelled/revived death ignored");
   v=add(l,new Cow());v.getPersistentData().putBoolean("test_mutating",true);v.getPersistentData().putBoolean("test_infected",true);
   LegacyKillSettlement.onLivingDeath(death(v,player));LegacyKillSettlement.onLivingDeath(death(v,player));
   check(player.biomass.getBiomassPoints()==0,"personal payout deferred");die(v);end(l);
   check(player.biomass.getBiomassPoints()==30 && old.biomass==0,"old player multipliers and separate wallet");
   LegacyKillSettlement.onLivingDeath(death(v,player));end(l);check(player.biomass.getBiomassPoints()==30,"duplicate rejected");
   player.infection=0;v=add(l,new Cow());LegacyKillSettlement.onLivingDeath(death(v,player));die(v);end(l);
   check(player.biomass.getBiomassPoints()==30,"healthy player cannot earn ordinary prey reward");
   var valued=add(l,new Valued());LegacyKillSettlement.onLivingDeath(death(valued,player));die(valued);end(l);
   check(player.biomass.getBiomassPoints()==67,"explicit biomass value preserves direct player exception");
   var tame=add(l,new TameKiller());tame.owner=player.getUUID();v=add(l,new Cow());LegacyKillSettlement.onLivingDeath(death(v,tame));die(v);end(l);
   check(player.biomass.getBiomassPoints()==72 && old.biomass==0,"tame owner paid personally");
   v=add(l,new Cow());LegacyKillSettlement.onLivingDeath(death(v,tame));die(v);l.getServer().testPlayerList.players.clear();end(l);
   check(player.biomass.getBiomassPoints()==72,"owner offline before settlement not paid");l.getServer().testPlayerList.players.put(player.getUUID(),player);
   v=add(l,new Cow());LegacyKillSettlement.onLivingDeath(death(v,tame));die(v);player.capabilityPresent=false;end(l);
   check(player.biomass.getBiomassPoints()==72,"missing capability does not pay");player.capabilityPresent=true;
   var legacy=add(l,new Killer());v=add(l,new Cow());LegacyKillSettlement.onLivingDeath(death(v,legacy));die(v);end(l);
   check(old.biomass==5 && player.biomass.getBiomassPoints()==72,"unbound killer credits only legacy dimension fund");
   var upgraded=add(l,new Killer());v=add(l,new Cow());LegacyKillSettlement.onLivingDeath(death(v,upgraded));
   check(HiveFocusGame.infect(l,UUID.randomUUID(),upgraded,new BlockPos(50,64,0)),"new bound identity");die(v);end(l);
   check(old.biomass==5,"late bound killer cannot credit dimension fund");
   var late=add(l,new Cow());LegacyKillSettlement.onLivingDeath(death(late,upgraded));die(late);end(l);
   check(old.biomass==5,"bound killer cannot credit dimension fund");
   System.out.println("LegacyKillSettlementTest: PASS (actual handler and queue; stubbed Forge, player, world and NBT)");
  }finally{try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
