import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.entity.CarnisSkystalkerEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.world.SkystalkerBirths;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.Random;
import java.util.UUID;
public final class SkystalkerBirthsTest {
    static void check(boolean v,String m) { if(!v) throw new AssertionError(m); }
    static final class FixedRandom extends Random { private static final long serialVersionUID = 1L; final float value; FixedRandom(float v) { value=v; } @Override public float nextFloat() { return value; } }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("skystalker-test-");
        try {
            ServerLevel l = new ServerLevel(new MinecraftServer(root),"overworld"); BlockPos basin = new BlockPos(1,2,3);
            CarnisConfig.SERVER.basinSkystalkerCap.value = 2;
            l.random=new FixedRandom(0); SkystalkerBirths.onBasinDigestion(l,basin); check(l.testSpawns==0,"unowned basin cannot spawn");
            Mob builder = new Mob(); UUID source = UUID.randomUUID();
            check(HiveFocusGame.infect(l, source, builder, new BlockPos(5,2,3)), "starter");
            var data = HiveEconomyStore.attachExisting(l); UUID hive = data.starter(source).plan().hive();
            l.testStates.put(basin.offset(1,0,0), com.carnis.mod.init.ModBlocks.ACID_FLESH.get().defaultBlockState());
            check(BasinEconomy.registerFromMember(l, basin, builder), "bind basin");
            check(data.credit(hive, 500), "test funds");
            l.random=new FixedRandom(0.5f); SkystalkerBirths.onBasinDigestion(l,basin); check(l.testSpawns==0,"chance preserved");
            l.random=new FixedRandom(0); l.testPhase=false; SkystalkerBirths.onBasinDigestion(l,basin); check(l.testSpawns==0,"phase preserved");
            l.testPhase=true; l.testSpawn=false; SkystalkerBirths.onBasinDigestion(l,basin);
            check(l.testSpawns==0 && data.available(hive)==650 && data.held(hive)==0,"failed spawn refunded");
            l.testSpawn=true; SkystalkerBirths.onBasinDigestion(l,basin); SkystalkerBirths.onBasinDigestion(l,basin);
            SkystalkerBirths.onBasinDigestion(l,basin); check(l.testSpawns==2 && data.available(hive)==490,"cap and paid births");
            check(HiveFocusGame.memberHive(l,(CarnisSkystalkerEntity)l.testPopulation.get(0)).equals(hive),"child owns hive");
            ((CarnisSkystalkerEntity)l.testPopulation.get(0)).alive=false;
            SkystalkerBirths.onBasinDigestion(l,basin); check(l.testSpawns==3 && data.available(hive)==410,"dead mob excluded");
            CarnisConfig.SERVER.basinSkystalkerCap.value=0; SkystalkerBirths.onBasinDigestion(l,basin); check(l.testSpawns==3,"zero disables");
            System.out.println("SkystalkerBirthsTest: PASS (stubbed world, accounting, chance and cap)");
        } finally {
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
