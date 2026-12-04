import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.economy.HiveEconomyData;
import com.carnis.mod.economy.HiveGameBindings;
import com.carnis.mod.economy.HiveGameBindings.Result;
import com.carnis.mod.entity.CerebralNexusEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import java.nio.file.Path;
import java.util.UUID;
public final class HiveGameBindingsTest {
    static void check(boolean ok, String msg) { if (!ok) throw new AssertionError(msg); }
    public static void main(String[] args) {
        MinecraftServer server = new MinecraftServer(Path.of(".")); ServerLevel level = new ServerLevel(server, "overworld");
        HiveEconomyData economy = HiveEconomyData.emptyImage(); UUID hive = UUID.randomUUID(), other = UUID.randomUUID();
        economy.createHive(hive, 100); economy.createHive(other, 100);
        BlockPos pos = new BlockPos(1,2,3); PulsingHeartBlockEntity heart = new PulsingHeartBlockEntity(pos);
        level.testHeart = heart; level.testBlockEntity = heart; level.testState.heart = true;
        level.testChunkLoaded = false;
        check(HiveGameBindings.registerHeart(level, pos, economy) == Result.UNAVAILABLE, "unloaded");
        level.testChunkLoaded = true;
        check(HiveGameBindings.registerHeart(level, pos, economy) == Result.UNBOUND, "no guessing");
        heart.identityValid = false;
        check(HiveGameBindings.registerHeart(level, pos, economy) == Result.INVALID, "invalid");
        heart.identityValid = true; heart.hive = UUID.randomUUID(); heart.instance = UUID.randomUUID();
        check(HiveGameBindings.registerHeart(level, pos, economy) == Result.UNKNOWN_HIVE, "unknown hive");
        heart.hive = hive;
        check(HiveGameBindings.registerHeart(level, pos, economy) == Result.REGISTERED, "register heart");
        check(HiveGameBindings.registerHeart(level, pos, economy) == Result.REGISTERED, "idempotent heart");
        heart.hive = other;
        check(HiveGameBindings.registerHeart(level, pos, economy) == Result.CONFLICT, "never reassign position");
        UUID id = UUID.randomUUID(); CerebralNexusEntity nexus = new CerebralNexusEntity();
        check(HiveGameBindings.registerNexus(level, id, economy) == Result.UNAVAILABLE, "missing entity");
        level.testEntities.put(id, nexus);
        check(HiveGameBindings.registerNexus(level, id, economy) == Result.UNBOUND, "unbound nexus");
        nexus.hive = hive;
        check(HiveGameBindings.registerNexus(level, id, economy) == Result.REGISTERED, "register nexus");
        nexus.hive = other;
        check(HiveGameBindings.registerNexus(level, id, economy) == Result.CONFLICT, "never reassign entity");
        server.sameThread = false;
        try { HiveGameBindings.registerHeart(level, pos, economy); throw new AssertionError("wrong thread"); }
        catch (IllegalStateException expected) { }
        System.out.println("HiveGameBindingsTest: PASS (stubbed game objects)");
    }
}
