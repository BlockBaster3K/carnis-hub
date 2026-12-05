import com.carnis.mod.economy.NaturalSpawnSource;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.SpawnGroupData;
import java.util.UUID;
public class NaturalSpawnSourceTest {
 static void check(boolean b, String m) { if (!b) throw new AssertionError(m); }
 public static void main(String[] args) {
   UUID a=UUID.randomUUID(), b=UUID.randomUUID();
   var group=NaturalSpawnSource.group(MobSpawnType.NATURAL,null,a);
   check(a.equals(NaturalSpawnSource.source(MobSpawnType.NATURAL,group)),"natural source");
   var sibling=NaturalSpawnSource.group(MobSpawnType.NATURAL,group,b);
   check(sibling==group && a.equals(NaturalSpawnSource.source(MobSpawnType.NATURAL,sibling)),"one group source");
   check(b.equals(NaturalSpawnSource.source(MobSpawnType.NATURAL,NaturalSpawnSource.group(MobSpawnType.NATURAL,null,b))),"independent group");
   for (var reason : new MobSpawnType[]{MobSpawnType.SPAWNER,MobSpawnType.SPAWN_EGG,MobSpawnType.COMMAND,MobSpawnType.STRUCTURE}) {
     check(NaturalSpawnSource.group(reason,null,a)==null && NaturalSpawnSource.source(reason,group)==null,"non-natural: "+reason);
   }
   SpawnGroupData foreign=new SpawnGroupData(){};
   check(NaturalSpawnSource.group(MobSpawnType.NATURAL,foreign,a)==foreign && NaturalSpawnSource.source(MobSpawnType.NATURAL,foreign)==null,"foreign group not overwritten");
   System.out.println("NaturalSpawnSourceTest: PASS (group policy, stub spawn types)");
 }
}
