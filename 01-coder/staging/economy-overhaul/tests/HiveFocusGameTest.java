import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;

public final class HiveFocusGameTest {
    static void check(boolean v, String s) { if (!v) throw new AssertionError(s); }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("focus-game-");
        try {
            var level = new ServerLevel(new MinecraftServer(root), "overworld");
            UUID source = UUID.randomUUID(); var origin = new BlockPos(5, 70, 5);
            var a = new Mob(); var b = new Mob(); var converted = new Mob();
            check(HiveFocusGame.infect(level, source, a, origin), "first inoculation");
            var data = HiveEconomyStore.attachExisting(level); var entry = data.starter(source);
            UUID hive = entry.plan().hive();
            check(data.available(hive) == 150 && data.reserve(hive) == 0, "focus grant");
            check(HiveFocusGame.infect(level, source, b, new BlockPos(6, 70, 5)), "group shares hive");
            check(data.available(hive) == 150 && HiveFocusGame.memberHive(level, b).equals(hive), "no second grant");
            check(HiveFocusGame.inherit(level, a, converted), "host conversion inheritance");
            check(HiveFocusGame.memberHive(level, converted).equals(hive), "converted owner");
            var stranger = new Mob();
            check(!HiveFocusGame.inherit(level, stranger, new Mob()), "unbound source rejected");
            UUID rival = UUID.randomUUID();
            check(!HiveFocusGame.infect(level, rival, converted, new BlockPos(80, 70, 5)), "cannot reassign member");
            check(data.starter(rival) == null, "no grant for conflicting host");
            var pos = new BlockPos(6, 69, 5); var heart = new PulsingHeartBlockEntity(pos);
            level.testBlockEntities.put(pos, heart);
            check(HiveFocusGame.mature(level, converted, heart), "registered heart matures");
            check(heart.hive.equals(hive) && data.reserve(hive) == 100 && data.available(hive) == 150, "heart inherits account");
            check(!HiveFocusGame.mature(level, stranger, heart), "unbound cannot mature");
            data.save(root.resolve("data/carnis_hive_economy_v6.dat").toFile());
            var reloaded = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(reloaded.starter(source).stage() == HiveStarterJournal.Stage.MATURE, "maturity saved");
            check(reloaded.available(hive) == 150 && reloaded.block(pos.asLong()).hive().equals(hive), "binding saved");
            System.out.println("HiveFocusGameTest: PASS (stubbed world, fake NBT)");
        } finally {
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
