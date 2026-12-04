import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.entity.CerebralNexusEntity;
import com.carnis.mod.economy.HiveGameDiagnostics;
import com.carnis.mod.economy.HiveGameDiagnostics.Status;
import com.carnis.mod.economy.HiveEconomyData;
import com.carnis.mod.economy.HiveOwnership;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import java.nio.file.Path;
import java.util.UUID;
public final class HiveGameDiagnosticsTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    public static void main(String[] args) {
        MinecraftServer server = new MinecraftServer(Path.of(".")); ServerLevel level = new ServerLevel(server, "overworld");
        HiveEconomyData data = HiveEconomyData.emptyImage(); UUID hive=UUID.randomUUID(), instance=UUID.randomUUID();
        data.createHive(hive, 100); data.credit(hive, 300); BlockPos pos = new BlockPos(1,2,3);
        check(HiveGameDiagnostics.heart(level,new BlockPos(1,999,3),data).status() == Status.OUT_OF_WORLD, "out of world");
        check(HiveGameDiagnostics.heart(level,pos,data).status() == Status.NOT_INDEXED, "not indexed");
        data.bindBlock(pos.asLong(),instance,hive,HiveOwnership.BlockKind.HEART); level.testChunkLoaded = false;
        var unloaded = HiveGameDiagnostics.heart(level,pos,data);
        check(unloaded.status() == Status.UNLOADED_OR_ABSENT && unloaded.available() == 300 && unloaded.reserve() == 100, "unloaded account");
        level.testChunkLoaded = true; level.testState.heart = true; PulsingHeartBlockEntity heart = new PulsingHeartBlockEntity(pos);
        heart.hive = hive; heart.instance = instance; level.testBlockEntity = heart;
        check(HiveGameDiagnostics.heart(level,pos,data).status() == Status.MATCH, "match");
        heart.identityValid = false; check(HiveGameDiagnostics.heart(level,pos,data).status() == Status.INVALID, "invalid");
        heart.identityValid = true; heart.instance = UUID.randomUUID();
        check(HiveGameDiagnostics.heart(level,pos,data).status() == Status.CONFLICT, "instance mismatch");
        UUID nexusId = UUID.randomUUID(); data.bindEntity(nexusId,hive,HiveOwnership.EntityKind.NEXUS);
        check(HiveGameDiagnostics.nexus(level,nexusId,data).status() == Status.UNLOADED_OR_ABSENT, "not loaded not deleted");
        CerebralNexusEntity nexus = new CerebralNexusEntity(); nexus.hive = hive; level.testEntities.put(nexusId,nexus);
        check(HiveGameDiagnostics.nexus(level,nexusId,data).status() == Status.MATCH, "nexus match");
        nexus.hive = UUID.randomUUID(); check(HiveGameDiagnostics.nexus(level,nexusId,data).status() == Status.CONFLICT, "nexus conflict");
        check(data.block(pos.asLong()).instance().equals(instance) && data.available(hive) == 300, "diagnostics do not mutate");
        server.sameThread = false;
        try { HiveGameDiagnostics.nexus(level,nexusId,data); throw new AssertionError("wrong thread"); }
        catch (IllegalStateException expected) { }
        System.out.println("HiveGameDiagnosticsTest: PASS (stubbed game objects)");
    }
}
