import com.carnis.mod.block.entity.StomachPoolBlockEntity;
import com.carnis.mod.economy.*;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;

public final class PhysicalOrganLifecycleTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("organ-lifecycle-");
        try {
            var level = new ServerLevel(new MinecraftServer(root), "overworld");
            Mob builder = new Mob(), foreign = new Mob(), unbound = new Mob();
            UUID first = UUID.randomUUID(), second = UUID.randomUUID();
            check(HiveFocusGame.infect(level, first, builder, new BlockPos(0,64,0)), "first hive");
            check(HiveFocusGame.infect(level, second, foreign, new BlockPos(100,64,0)), "second hive");
            var data = HiveEconomyStore.attachExisting(level); UUID hive = data.starter(first).plan().hive();
            var pos = new BlockPos(4,64,4); var pool = new StomachPoolBlockEntity();
            level.testBlockEntities.put(pos, pool);
            check(BasinEconomy.registerPhysicalFromMember(level, pos, builder), "register physical");
            var original = BasinEconomy.binding(level, pos); UUID instance = original.instance();
            check(original.kind() == HiveOwnership.BlockKind.DIGESTIVE_ORGAN && hive.equals(original.hive()), "physical type and owner");
            check(BasinEconomy.registerPhysicalFromMember(level, pos, builder), "idempotent same instance");
            check(!BasinEconomy.mayUpgradePhysical(level, pos, foreign) && !BasinEconomy.mayUpgradePhysical(level, pos, unbound), "no foreign or unbound upgrade");
            check(BasinEconomy.mayUpgradePhysical(level, pos, builder), "owner allowed");
            check(data.credit(hive, 200), "fund upgrade");
            var claim = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), hive, HiveSpendJournal.Action.INFECT_BLOCK, pos.asLong(), UUID.randomUUID());
            check(data.beginSpend(claim) == HiveSpendJournal.Result.APPLIED && !BasinEconomy.mayUpgradePhysical(level,pos,builder), "claim blocks upgrade selection");
            check(data.settleSpend(claim.transaction(), HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT) == HiveSpendJournal.Result.APPLIED, "release claim");
            var ticket = BasinEconomy.beginUpgrade(level, pos, builder);
            check(ticket != null && data.available(hive) == 230 && data.held(hive) == 120, "upgrade hold 120");
            BasinEconomy.settleUpgrade(level, pos, ticket, false);
            check(data.available(hive) == 350 && data.held(hive) == 0, "unchanged original refunded");
            var success = BasinEconomy.beginUpgrade(level, pos, builder);
            check(success != null, "success prepare");
            BasinEconomy.physicalRemoved(level, pos);
            var upgraded = new StomachPoolBlockEntity(); level.testBlockEntities.put(pos, upgraded);
            check(BasinEconomy.registerPhysicalFromMember(level, pos, builder), "register upgraded organ");
            check(!BasinEconomy.binding(level, pos).instance().equals(instance), "upgrade receives a fresh instance");
            BasinEconomy.settleUpgrade(level, pos, success, true);
            check(data.available(hive) == 230 && data.held(hive) == 0, "upgrade paid exactly once");
            pool = upgraded; instance = BasinEconomy.binding(level, pos).instance();
            var failed = BasinEconomy.beginUpgrade(level, pos, builder);
            check(failed != null, "reserve again");
            level.testBlockEntities.put(pos, new StomachPoolBlockEntity());
            check(BasinEconomy.binding(level, pos) == null, "replacement has no inheritance");
            check(!BasinEconomy.registerPhysicalFromMember(level, pos, builder), "cannot adopt stale registry");
            BasinEconomy.settleUpgrade(level, pos, failed, false);
            check(data.held(hive) == 120 && data.spend(failed.tx()).state() == HiveSpendJournal.State.HELD, "uncertain does not refund");
            level.testBlockEntities.put(pos, pool);
            BasinEconomy.physicalRemoved(level, pos);
            check(data.block(pos.asLong()) == null, "matching removal clears only matching record");
            var maw = new StomachPoolBlockEntity(); level.testBlockEntities.put(pos, maw);
            check(BasinEconomy.registerPhysicalFromMember(level, pos, builder), "explicitly register new organ");
            check(!BasinEconomy.binding(level, pos).instance().equals(instance), "new instance UUID");
            // A delayed removal of the old instance must not remove the new record.
            level.testBlockEntities.put(pos, pool); BasinEconomy.physicalRemoved(level, pos);
            level.testBlockEntities.put(pos, maw);
            check(BasinEconomy.binding(level, pos) != null, "delayed old removal ignored");
            var fluid = new BlockPos(8,64,8);
            level.testStates.put(fluid.offset(1,0,0), com.carnis.mod.init.ModBlocks.ACID_FLESH.get().defaultBlockState());
            check(BasinEconomy.registerFromMember(level, fluid, builder), "fluid basin registered separately");
            check(data.block(fluid.asLong()).kind() == HiveOwnership.BlockKind.FLUID_BASIN, "fluid type");
            level.testBasinIntact = false;
            check(BasinEconomy.binding(level, fluid) == null, "damaged fluid basin paused");
            System.out.println("PhysicalOrganLifecycleTest: PASS (stubbed objects and fake NBT; not crash atomic)");
        } finally {
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
