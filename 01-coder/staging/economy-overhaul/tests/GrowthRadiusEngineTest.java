import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.world.infection.VeinMutationEngine;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.Blocks;
import java.nio.file.*;
import java.util.*;

/** Actual paid engine and journal with simulated level, anchors and chunk index. */
public final class GrowthRadiusEngineTest {
    static void check(boolean b,String message) { if (!b) throw new AssertionError(message); }
    static boolean attempt(Path root,int distance,boolean unloaded,boolean wrongHive) throws Exception {
        var level=new ServerLevel(new MinecraftServer(root),"radius-"+distance+"-"+unloaded+"-"+wrongHive);
        var mob=new Mob();var seed=UUID.randomUUID();var heartPos=new BlockPos(0,65,0);
        check(HiveFocusGame.infect(level,seed,mob,new BlockPos(0,64,0)),"starter");
        var data=HiveEconomyStore.attachExisting(level); var hive=data.starter(seed).plan().hive();
        var source=new BlockPos(distance,65,0);var target=new BlockPos(distance+1,65,0);
        for (var p:List.of(source,target)) {var state=Blocks.DIRT.defaultBlockState();state.solid=true;level.testStates.put(p,state);}
        check(SeedBufferEconomy.seed(level,mob,source,level.getBlockState(source),ModBlocks.VEINED_SOIL.get().defaultBlockState(),()->true),"owned source");
        var heart=new com.carnis.mod.block.entity.PulsingHeartBlockEntity(heartPos);
        level.testStates.put(heartPos,ModBlocks.PULSING_HEART.get().defaultBlockState());level.testBlockEntities.put(heartPos,heart);
        check(HiveFocusGame.mature(level,mob,heart),"mature");level.testHeart=heart;level.testInfectionPositions.add(heartPos);
        level.random=new RandomSource(){public int nextInt(int bound){return bound-1;}public float nextFloat(){return 0;}};
        if (unloaded) level.testUnloaded.add(source);
        VeinMutationEngine.boostPaidSource(level,source,wrongHive?UUID.randomUUID():hive,heartPos);
        for (var e:level.testStates.entrySet()) if (e.getValue().is(ModBlocks.FLESH_VEINS.get())) {
            check(hive.equals(VeinGrowthEconomy.owner(level,e.getKey())),"growth must be journaled and owned");return true;
        }
        return false;
    }
    public static void main(String[] args)throws Exception {
        var root=Files.createTempDirectory("growth-radius-");
        try {
            check(attempt(root,48,false,false),"boost works at 48 blocks");
            check(attempt(root,64,false,false),"boost works at exactly 64 blocks");
            check(!attempt(root,65,false,false),"ordinary source gate still stops a source beyond 64");
            check(!attempt(root,64,true,false),"unloaded source is not activated");
            check(!attempt(root,64,false,true),"other hive cannot activate a source");
            System.out.println("GrowthRadiusEngineTest: PASS (actual engine, simulated world; not a runtime heart test)");
        } finally {try(var paths=Files.walk(root)){paths.sorted(Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
    }
}
