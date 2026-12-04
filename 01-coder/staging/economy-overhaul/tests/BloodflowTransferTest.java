import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.capability.biomass.PlayerBiomassData;
import com.carnis.mod.world.BloodflowTransfer;
import com.carnis.mod.world.BloodflowTransfer.Result;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import java.nio.file.Path;
import java.util.UUID;
public final class BloodflowTransferTest {
    static void check(boolean b, String s) { if (!b) throw new AssertionError(s); }
    public static void main(String[] args) {
        MinecraftServer server = new MinecraftServer(Path.of(".")); ServerLevel level = new ServerLevel(server, "overworld");
        BlockPos pos = new BlockPos(1,2,3); PulsingHeartBlockEntity heart = new PulsingHeartBlockEntity(pos);
        PlayerBiomassData player = new PlayerBiomassData(); player.setBiomassPoints(500); heart.biomass = 10;
        check(BloodflowTransfer.toLegacyHeart(level, pos, player, 200) == Result.HEART_UNAVAILABLE, "missing heart");
        level.testBlockEntity = heart; level.testState.heart = true; level.testChunkLoaded = false;
        check(BloodflowTransfer.toLegacyHeart(level, pos, player, 200) == Result.HEART_UNAVAILABLE, "unloaded");
        level.testChunkLoaded = true; heart.hive = UUID.randomUUID();
        check(BloodflowTransfer.toLegacyHeart(level, pos, player, 200) == Result.WRONG_ECONOMY, "bound refuses legacy");
        heart.hive = null; heart.identityValid = false;
        check(BloodflowTransfer.toLegacyHeart(level, pos, player, 200) == Result.WRONG_ECONOMY, "corrupt identity refuses");
        heart.identityValid = true; heart.biomass = Long.MAX_VALUE - 199;
        check(BloodflowTransfer.toLegacyHeart(level, pos, player, 200) == Result.OVERFLOW, "overflow refuses");
        check(player.getBiomassPoints() == 500 && heart.biomass == Long.MAX_VALUE - 199, "failures free");
        heart.biomass = 10; player.setBiomassPoints(199);
        check(BloodflowTransfer.toLegacyHeart(level, pos, player, 200) == Result.POOR && heart.biomass == 10, "poor free");
        player.setBiomassPoints(500);
        check(BloodflowTransfer.toLegacyHeart(level, pos, player, 200) == Result.SUCCESS
                && player.getBiomassPoints() == 300 && heart.biomass == 210, "exact transfer");
        server.sameThread = false;
        try { BloodflowTransfer.toLegacyHeart(level, pos, player, 1); throw new AssertionError("wrong thread"); }
        catch (IllegalStateException expected) { }
        System.out.println("BloodflowTransferTest: PASS (4.11 player data, stubbed game objects)");
    }
}
