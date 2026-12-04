import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.capability.biomass.PlayerBiomassData;
import com.carnis.mod.world.BloodflowTransfer;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;

public final class HiveHeartExperimentTest {
    private static void check(boolean value, String message) { if (!value) throw new AssertionError(message); }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("carnis-heart-exp-");
        try {
            var server = new MinecraftServer(root);
            var level = new ServerLevel(server, "overworld");
            var a = new BlockPos(0, 64, 0); var b = new BlockPos(64, 64, 0);
            var heartA = new PulsingHeartBlockEntity(a); var heartB = new PulsingHeartBlockEntity(b);
            level.testState.heart = true;
            level.testBlockEntities.put(a, heartA); level.testBlockEntities.put(b, heartB);
            check(HiveHeartExperiment.activate(level, a).startsWith("OK "), "bind A");
            check(HiveHeartExperiment.activate(level, b).startsWith("OK "), "bind B");
            check(!HiveHeartExperiment.activate(level, a).startsWith("OK "), "do not bind twice");
            var data = HiveEconomyStore.attachExisting(level);
            UUID hiveA = heartA.hive, hiveB = heartB.hive;
            check(!hiveA.equals(hiveB), "distinct hives");
            check(data.available(hiveA) == 150 && data.available(hiveB) == 150, "grant isolated");
            check(HiveHeartExperiment.reserve(level, heartA, 80, "larva") == null, "reserve protected");
            PlayerBiomassData player = new PlayerBiomassData(); player.addBiomassPoints(200);
            check(BloodflowTransfer.toLegacyHeart(level, a, player, 200) == BloodflowTransfer.Result.SUCCESS, "ritual");
            check(player.getBiomassPoints() == 0 && data.available(hiveA) == 350 && data.available(hiveB) == 150, "transfer isolated");
            UUID tx = HiveHeartExperiment.reserve(level, heartA, 80, "larva");
            check(tx != null && data.available(hiveA) == 270 && data.held(hiveA) == 80, "hold");
            HiveHeartExperiment.settle(level, heartA, tx, false, "larva");
            check(data.available(hiveA) == 350 && data.held(hiveA) == 0, "failed spawn refunded");
            tx = HiveHeartExperiment.reserve(level, heartA, 80, "larva");
            HiveHeartExperiment.settle(level, heartA, tx, true, "larva");
            check(data.available(hiveA) == 270, "successful spawn paid");
            Mob prey = new Mob();
            check(HiveHeartExperiment.consumePrey(level, heartA, prey, false), "pool prey");
            check(data.available(hiveA) == 300, "normal prey pays 30");
            check(!HiveHeartExperiment.consumePrey(level, heartB, prey, true), "prey cannot pay another hive");
            check(data.available(hiveB) == 150, "other hive unchanged");
            var file = root.resolve("data/carnis_hive_economy_v6.dat");
            data.save(file.toFile());
            var reloaded = HiveEconomyData.openExisting(file);
            check(reloaded.available(hiveA) == 300 && reloaded.available(hiveB) == 150, "reload accounts");
            check(reloaded.preyReceipt(prey.getUUID()) != null, "reload receipt");
            System.out.println("HiveHeartExperimentTest: PASS (stubbed world and fake NBT)");
        } finally {
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
