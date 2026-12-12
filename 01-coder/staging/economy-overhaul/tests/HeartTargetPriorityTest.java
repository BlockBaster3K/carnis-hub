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

/** Actual mutation engine and journal, with simulated chunks and block callbacks. */
public final class HeartTargetPriorityTest {
    static void check(boolean b, String message) { if (!b) throw new AssertionError(message); }
    static final BlockPos HEART = new BlockPos(0,65,0), SOURCE = new BlockPos(3,64,0),
            NEAR = new BlockPos(2,64,0), FAR = new BlockPos(4,64,0);
    static final class Fixture {
        final ServerLevel level;
        final HiveEconomyData data;
        final UUID hive;
        Fixture(Path root, String name) throws Exception {
            level = new ServerLevel(new MinecraftServer(root), name);
            var mob = new Mob(); var id = UUID.randomUUID();
            check(HiveFocusGame.infect(level,id,mob,new BlockPos(0,64,0)), "focus");
            data = HiveEconomyStore.attachExisting(level); hive = data.starter(id).plan().hive();
            for (BlockPos p : List.of(SOURCE,NEAR,FAR)) {
                var ground = Blocks.DIRT.defaultBlockState(); ground.solid=true; level.testStates.put(p,ground);
            }
            check(SeedBufferEconomy.seed(level,mob,SOURCE,level.getBlockState(SOURCE),
                    ModBlocks.VEINED_SOIL.get().defaultBlockState(),()->true), "seed");
            var heart = new com.carnis.mod.block.entity.PulsingHeartBlockEntity(HEART);
            level.testStates.put(HEART,ModBlocks.PULSING_HEART.get().defaultBlockState());
            level.testBlockEntities.put(HEART,heart);
            check(HiveFocusGame.mature(level,mob,heart), "mature");
            level.testHeart=heart; level.testInfectionPositions.add(HEART);
            // EAST first, so without distance prioritization the farther host wins.
            level.random = new RandomSource() {
                public int nextInt(int bound) { return bound-1; }
                public float nextFloat() { return 0; }
            };
        }
        BlockPos selectedHost() {
            for (var e : level.testStates.entrySet()) {
                var state = e.getValue();
                if (state.is(ModBlocks.FLESH_VEINS.get()) && state.testFace != null) {
                    check(hive.equals(VeinGrowthEconomy.owner(level,e.getKey())), "selected vein has committed owner");
                    return e.getKey().relative(state.testFace);
                }
            }
            return null;
        }
    }
    public static void main(String[] args) throws Exception {
        Path root=Files.createTempDirectory("heart-target-");
        try {
            var near=new Fixture(root,"near");
            VeinMutationEngine.boostPaidSource(near.level,SOURCE,near.hive,HEART);
            check(NEAR.equals(near.selectedHost()), "boost prefers nearer candidate over first random candidate");
            var natural=new Fixture(root,"natural");
            VeinMutationEngine.tickFlesh(natural.level,SOURCE,natural.level.random);
            check(FAR.equals(natural.selectedHost()), "natural tick retains randomized ordering");
            var blocked=new Fixture(root,"unloaded"); blocked.level.testUnloaded.add(NEAR);
            VeinMutationEngine.boostPaidSource(blocked.level,SOURCE,blocked.hive,HEART);
            check(FAR.equals(blocked.selectedHost()), "unloaded nearest target does not block farther one");
            var enclosed=new Fixture(root,"enclosed");
            for (var direction : net.minecraft.core.Direction.values()) {
                var pos=NEAR.relative(direction);
                if (pos.equals(SOURCE)) continue;
                var stone=Blocks.DIRT.defaultBlockState(); stone.solid=true; enclosed.level.testStates.put(pos,stone);
            }
            enclosed.level.random = new RandomSource() {
                public int nextInt(int bound) { return bound-1; }
                public float nextFloat() { return 0.99f; } // test blocked buried host before surface fallback
            };
            VeinMutationEngine.boostPaidSource(enclosed.level,SOURCE,enclosed.hive,HEART);
            check(FAR.equals(enclosed.selectedHost()), "sealed nearer target falls back without direct mutation");
            check(enclosed.level.getBlockState(NEAR).is(Blocks.DIRT), "sealed target not rewritten");
            var foreign=new Fixture(root,"foreign"); int calls=foreign.level.testSetCalls;
            VeinMutationEngine.boostPaidSource(foreign.level,SOURCE,UUID.randomUUID(),HEART);
            check(foreign.selectedHost()==null && foreign.level.testSetCalls==calls, "other hive cannot activate source");
            System.out.println("HeartTargetPriorityTest: PASS (actual engine/journal, simulated world)");
        } finally {
            try (var paths=Files.walk(root)) { paths.sorted(Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}}); }
        }
    }
}
