import com.carnis.mod.economy.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Comparator;
import java.util.Locale;
import java.util.UUID;

/** Actual Windows filesystem with stubbed Minecraft classes and fake NBT. */
public final class WindowsEconomyStoreTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 public static void main(String[] args)throws Exception {
  check(System.getProperty("os.name").toLowerCase(Locale.ROOT).startsWith("windows"),"real Windows runner required");
  Path root=Files.createTempDirectory("carnis-windows-store-");
  try {
   var s=new MinecraftServer(root);var l=new ServerLevel(s,"overworld");
   var data=HiveEconomyStore.openOrInitializeNewWorld(l);var seed=UUID.randomUUID();var member=new Mob();
   check(HiveFocusGame.infect(l,seed,member,new BlockPos(0,64,0)),"start focus");
   var hive=data.starter(seed).plan().hive();check(data.credit(hive,200),"credit");data.flushDurably();
   var file=root.resolve("data/carnis_hive_economy_v6.dat");var marker=root.resolve("data/carnis_hive_economy_v6.initialized");
   check(Files.isRegularFile(file)&&Files.isRegularFile(marker),"snapshot and marker exist");
   var reloaded=HiveEconomyStore.attachExisting(new ServerLevel(s,"overworld"));
   check(reloaded.available(hive)==350,"ledger survives reopen");
   Files.delete(file);
   try{HiveEconomyStore.openOrInitializeNewWorld(new ServerLevel(s,"overworld"));throw new AssertionError("initialized missing snapshot was recreated");}
   catch(java.io.IOException expected) { }
   check(!Files.exists(file),"missing snapshot never automatically reset");
   System.out.println("WindowsEconomyStoreTest: PASS (real Windows filesystem, stub world and fake NBT)");
  } finally {try(var paths=Files.walk(root)){paths.sorted(Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
