import com.carnis.mod.block.entity.GastricBasinAnchorBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;
public final class FluidBasinAnchorTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("fluid-anchor-");
        try {
            var level = new ServerLevel(new MinecraftServer(root), "overworld");
            Mob builder = new Mob(), foreign = new Mob(); UUID seed = UUID.randomUUID(), other = UUID.randomUUID();
            check(HiveFocusGame.infect(level, seed, builder, new BlockPos(0,64,0)), "starter");
            check(HiveFocusGame.infect(level, other, foreign, new BlockPos(100,64,0)), "other hive");
            var data = HiveEconomyStore.attachExisting(level); UUID hive = data.starter(seed).plan().hive();
            var center = new BlockPos(5,64,0); var anchorPos = center.offset(1,0,0);
            level.testStates.put(anchorPos, ModBlocks.ACID_FLESH.get().defaultBlockState());
            check(BasinEconomy.registerFromMember(level, center, builder), "create anchor");
            var old = (GastricBasinAnchorBlockEntity) level.getBlockEntity(anchorPos);
            var binding = BasinEconomy.binding(level, center);
            check(binding != null && binding.hive().equals(hive) && old.centerPosition() == center.asLong(), "live exact identity");
            UUID oldId = binding.instance();
            check(com.carnis.mod.world.CarnisWorldData.get(level).hasBasin(center), "position indexed");
            check(BasinEconomy.noteBasinPrey(level, center) == 1 && BasinEconomy.noteBasinPrey(level, center) == 2, "anchor progress");
            check(BasinEconomy.noteBasinSacrifice(level, center, "zombie") == 1, "sacrifice progress");
            check(BasinEconomy.registerFromMember(level, center, builder), "retry original");
            check(!BasinEconomy.registerFromMember(level, center, foreign), "foreign cannot claim");
            level.testUnloaded.add(anchorPos);
            check(BasinEconomy.binding(level, center) == null && data.block(center.asLong()) != null, "unloaded does not delete");
            level.testUnloaded.clear(); level.testBasinIntact = false;
            check(BasinEconomy.binding(level, center) == null, "broken geometry pauses");
            level.testBasinIntact = true;
            check(BasinEconomy.noteBasinPrey(level, center) == 3 && BasinEconomy.noteBasinSacrifice(level, center, "zombie") == 1, "temporary damage preserves progress");
            var fake = new GastricBasinAnchorBlockEntity(); level.testBlockEntities.put(anchorPos, fake);
            check(BasinEconomy.binding(level, center) == null, "new unbound anchor does not inherit");
            check(!BasinEconomy.registerFromMember(level, center, builder), "stale record cannot adopt replacement");
            level.testBlockEntities.put(anchorPos, old); BasinEconomy.fluidAnchorRemoved(level, anchorPos);
            check(data.block(center.asLong()) == null && !com.carnis.mod.world.CarnisWorldData.get(level).hasBasin(center), "confirmed removal clears records");
            level.testStates.put(anchorPos, ModBlocks.ACID_FLESH.get().defaultBlockState()); level.testBlockEntities.remove(anchorPos);
            check(BasinEconomy.registerFromMember(level, center, builder), "fresh basin registers again");
            var fresh = (GastricBasinAnchorBlockEntity) level.getBlockEntity(anchorPos);
            check(!BasinEconomy.binding(level, center).instance().equals(oldId), "fresh instance");
            check(BasinEconomy.noteBasinPrey(level, center) == 1 && BasinEconomy.noteBasinSacrifice(level, center, "zombie") == 1, "new instance starts fresh progress");
            check(BasinEconomy.resetBasinAssembly(level, center) && BasinEconomy.noteBasinPrey(level, center) == 1, "successful reset");
            level.testBlockEntities.put(anchorPos, old); BasinEconomy.fluidAnchorRemoved(level, anchorPos);
            level.testBlockEntities.put(anchorPos, fresh);
            check(BasinEconomy.binding(level, center) != null, "delayed removal ignored");
            var failed = new BlockPos(9,64,0); var failedAnchor = failed.offset(1,0,0);
            level.testStates.put(failedAnchor, ModBlocks.ACID_FLESH.get().defaultBlockState()); level.testSetBlockSucceeds = false;
            check(!BasinEconomy.registerFromMember(level, failed, builder) && data.block(failed.asLong()) == null, "failed placement no record");
            level.testSetBlockSucceeds = true;
            level.testBlockEntities.put(failedAnchor, new Object());
            check(!BasinEconomy.registerFromMember(level, failed, builder), "never overwrite block entity");
            level.testBlockEntities.remove(failedAnchor);
            level.testBasinRadius = 2; var large = new BlockPos(20,64,0); var largeAnchor = large.offset(2,0,0);
            level.testStates.put(largeAnchor, ModBlocks.ACID_FLESH.get().defaultBlockState());
            check(BasinEconomy.registerFromMember(level, large, builder) && BasinEconomy.binding(level, large) != null, "large basin rim");
            System.out.println("FluidBasinAnchorTest: PASS (stubbed world and fake NBT; no Forge/chunk persistence)");
        } finally {
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
