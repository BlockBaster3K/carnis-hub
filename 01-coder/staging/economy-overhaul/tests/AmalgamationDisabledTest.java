import com.carnis.mod.event.AmalgamationHandler;
import com.carnis.mod.economy.*;
import com.carnis.mod.world.CarnisWorldData;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.event.level.LevelEvent;
import java.nio.file.Files;
import java.util.UUID;

public final class AmalgamationDisabledTest {
 static void check(boolean ok,String msg){if(!ok)throw new AssertionError(msg);}
 public static void main(String[]args)throws Exception{
  var root=Files.createTempDirectory("amalgamation-paused-");
  try{
   var l=new ServerLevel(new MinecraftServer(root),"overworld");var p=new BlockPos(0,64,0);
   var a=new Mob();var seed=UUID.randomUUID();check(HiveFocusGame.infect(l,seed,a,p),"hive");
   var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(seed).plan().hive();
   var b=new Mob();var c=new Mob();var d=new Mob();
   l.testPopulation.add(a);l.testPopulation.add(b);l.testPopulation.add(c);l.testPopulation.add(d);
   var world=CarnisWorldData.get(l);world.addBiomassPoints(1000);long before=data.available(hive);
   for(int i=0;i<100;i++){
    AmalgamationHandler.onDamage(new LivingHurtEvent());AmalgamationHandler.onHighBiomassPulse(l,p);
    AmalgamationHandler.onLevelTick(new TickEvent.LevelTickEvent(l,TickEvent.Phase.END));
   }
   AmalgamationHandler.onLevelUnload(new LevelEvent.Unload(l));
   check(l.testSpawns==0 && l.testSetCalls==0 && l.testPopulation.size()==4
         && a.isAlive() && b.isAlive() && c.isAlive() && d.isAlive()
         && data.available(hive)==before && world.biomass==1000,
         "damage and heart pulse neither spawn nor sacrifice nor debit");
   System.out.println("AmalgamationDisabledTest: PASS (actual inert entry points; stubbed world and events)");
  }finally{try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception ex){throw new RuntimeException(ex);}});}}
 }
}
