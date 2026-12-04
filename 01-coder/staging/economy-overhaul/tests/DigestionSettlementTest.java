import com.carnis.mod.block.entity.StomachPoolBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.world.DigestionSettlement;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.animal.Cow;
import java.nio.file.Files;
import java.util.UUID;

public final class DigestionSettlementTest {
    static void check(boolean b, String msg) { if (!b) throw new AssertionError(msg); }
    static <T extends LivingEntity> T register(ServerLevel l, T e) { e.testLevel=l; l.testEntities.put(e.getUUID(),e); return e; }
    static void die(LivingEntity e) { e.alive = false; e.pose = Pose.DYING; }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("digestion-test-");
        try {
            ServerLevel level = new ServerLevel(new MinecraftServer(root), "overworld");
            BlockPos pos = new BlockPos(1,2,3); Mob builder = new Mob(); UUID seed = UUID.randomUUID();
            check(HiveFocusGame.infect(level, seed, builder, new BlockPos(4,2,3)), "start");
            var data = HiveEconomyStore.attachExisting(level); UUID hive = data.starter(seed).plan().hive();
            var organ = new StomachPoolBlockEntity(); level.testBlockEntities.put(pos, organ);
            check(BasinEconomy.registerPhysicalFromMember(level, pos, builder), "bind");
            level.testTime = 100;
            Cow cow = register(level, new Cow()); var cowTarget = DigestionSettlement.mark(level, pos, cow);
            check(cowTarget != null && cowTarget.hive().equals(hive), "mark");
            check(cow.getPersistentData().getBoolean("carnis:pool_dissolving")
                    && cow.getPersistentData().getLong("carnis:pool_dissolving_until") == 200, "mark before death");
            die(cow); check(DigestionSettlement.complete(level, cow, cowTarget, false) && data.available(hive) == 180, "pool cow");
            check(!DigestionSettlement.complete(level, cow, cowTarget, true) && data.available(hive) == 180, "same death not twice");
            Cow maw = register(level, new Cow()); var mawTarget = DigestionSettlement.mark(level, pos, maw); die(maw);
            check(DigestionSettlement.complete(level, maw, mawTarget, true) && data.available(hive) == 220, "maw cow forty");
            Mob cancelled = register(level, new Mob()); var cancelledTarget = DigestionSettlement.mark(level, pos, cancelled); cancelled.alive = false;
            check(!DigestionSettlement.complete(level, cancelled, cancelledTarget, false), "cancelled");
            check(!cancelled.getPersistentData().getBoolean("carnis:pool_dissolving"), "cancelled clears suppression");
            Mob hiveMember = new Mob(); hiveMember.hive = true;
            check(DigestionSettlement.mark(level, pos, hiveMember) == null, "hive excluded");
            check(DigestionSettlement.mark(level, pos, new LivingEntity()) == null, "non-mob excluded");
            Cow victim = register(level, new Cow()); var target = DigestionSettlement.mark(level, pos, victim); die(victim);
            level.testBlockEntities.put(pos, new StomachPoolBlockEntity());
            check(!DigestionSettlement.complete(level, victim, target, false), "replacement cannot claim");
            check(DigestionSettlement.mark(level, pos, new Cow()) == null, "replacement cannot begin");
            check(data.available(hive) == 220, "no payout on replacement");
            System.out.println("DigestionSettlementTest: PASS (stubbed world and receipt)");
        } finally {
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
