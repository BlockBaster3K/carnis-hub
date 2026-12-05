import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;
public class NaturalSeedAreaTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 public static void main(String[] args)throws Exception {
  var root=Files.createTempDirectory("natural-area-");
  try {
   var level=new ServerLevel(new MinecraftServer(root),"area");
   var p=new BlockPos(0,64,0); var source=UUID.randomUUID();
   check("ok".equals(NaturalSeedArea.check(level,p,source)),"clear area");
   level.testUnloadedChunks.add("-3,-3");
   check("unloaded_chunk".equals(NaturalSeedArea.check(level,p,source)),"do not force load");
   level.testUnloadedChunks.clear();
   var heartPos=new BlockPos(10,64,0);level.testBlockEntities.put(heartPos,new PulsingHeartBlockEntity(heartPos));
   check("near_heart".equals(NaturalSeedArea.check(level,p,source)),"near physical heart");
   level.testBlockEntities.clear();
   var host=new Mob();check(HiveFocusGame.infect(level,source,host,p),"first focus");
   check("near_indexed_focus_or_heart".equals(NaturalSeedArea.check(level,new BlockPos(48,64,0),UUID.randomUUID())),"indexed radius boundary");
   check("ok".equals(NaturalSeedArea.check(level,new BlockPos(49,64,0),UUID.randomUUID())),"outside radius");
   level.testUnloadedChunks.add("-3,-3");
   check("ok".equals(NaturalSeedArea.check(level,p,source)),"same source reuses focus");
   System.out.println("NaturalSeedAreaTest: PASS (stub chunks and fake NBT)");
  } finally {try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
