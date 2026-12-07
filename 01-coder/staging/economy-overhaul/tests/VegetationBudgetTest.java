import com.carnis.mod.economy.FleshVegetationEconomy;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import java.nio.file.Files;
import java.util.UUID;
public final class VegetationBudgetTest {
 static void check(boolean b,String message){if(!b)throw new AssertionError(message);}
 public static void main(String[] args)throws Exception {
  var root=Files.createTempDirectory("vegetation-budget");
  try {
   var server=new MinecraftServer(root); var level=new ServerLevel(server,"overworld");
   var a=UUID.randomUUID();var b=UUID.randomUUID();
   for(int i=0;i<FleshVegetationEconomy.MAX_BLOCKS_PER_SECOND;i++)check(FleshVegetationEconomy.takeBudget(level,a),"within per-hive budget");
   check(!FleshVegetationEconomy.takeBudget(level,a),"same window cap");
   check(FleshVegetationEconomy.takeBudget(level,b),"independent hive");
   level.testTime=19;check(!FleshVegetationEconomy.takeBudget(level,a),"still same window");
   level.testTime=20;check(FleshVegetationEconomy.takeBudget(level,a),"budget resets each second of game ticks");
   var other=new ServerLevel(server,"other");check(FleshVegetationEconomy.takeBudget(other,a),"independent dimensions");
   System.out.println("VegetationBudgetTest: PASS (simulated server ticks)");
  }finally{try(var files=Files.walk(root)){files.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
