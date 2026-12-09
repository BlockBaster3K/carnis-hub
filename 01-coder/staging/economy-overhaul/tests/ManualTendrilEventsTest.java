import com.carnis.mod.entity.ParasiticTendrilEntity;
import com.carnis.mod.event.ManualTendrilEvents;
import com.carnis.mod.economy.*;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import java.nio.file.Files;
import java.util.UUID;
public class ManualTendrilEventsTest {
 static void check(boolean b,String msg){if(!b)throw new AssertionError(msg);}
 static void join(ServerLevel l,ParasiticTendrilEntity t,boolean loaded){t.testLevel=l;ManualTendrilEvents.joined(new EntityJoinLevelEvent(t,l,loaded));}
 public static void main(String[] args)throws Exception {
  var root=Files.createTempDirectory("manual-event-");try {
   var l=new ServerLevel(new MinecraftServer(root),"event");
   var fresh=new ParasiticTendrilEntity();join(l,fresh,false);
   check(fresh.getPersistentData().getBoolean(ManualHiveBootstrap.PENDING),"new artificial tendril pending");
   check(!Files.exists(root.resolve("event/data/carnis_hive_economy_v6.dat")),"join does not touch world or grant");
   var saved=new ParasiticTendrilEntity();join(l,saved,true);check(!saved.getPersistentData().getBoolean(ManualHiveBootstrap.PENDING),"saved legacy not upgraded");
   var natural=new ParasiticTendrilEntity();natural.getPersistentData().putUUID(HiveFocusGame.NATURAL_SOURCE,UUID.randomUUID());join(l,natural,false);check(!natural.getPersistentData().getBoolean(ManualHiveBootstrap.PENDING),"natural source excluded");
   var excluded=new ParasiticTendrilEntity();excluded.excludeManualBootstrap();join(l,excluded,false);check(!excluded.getPersistentData().getBoolean(ManualHiveBootstrap.PENDING),"natural or bulb birth excluded");
   var bound=new ParasiticTendrilEntity();bound.getPersistentData().putUUID("carnis:economy_hive",UUID.randomUUID());join(l,bound,false);check(!bound.getPersistentData().getBoolean(ManualHiveBootstrap.PENDING),"produced bound member not regranted");
   var corrupt=new ParasiticTendrilEntity();corrupt.getPersistentData().put("carnis:economy_hive",new net.minecraft.nbt.CompoundTag());join(l,corrupt,false);check(!corrupt.getPersistentData().getBoolean(ManualHiveBootstrap.PENDING),"bad identity not converted to manual");
   System.out.println("ManualTendrilEventsTest: PASS (actual event, stub Forge/entity)");
  }finally{try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
