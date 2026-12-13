import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.block.entity.StomachPoolBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.List;
import java.util.UUID;

/** Real ownership/upgrade preflight with fake NBT and simulated chunks. */
public final class HiveUpgradePresenceTest {
    static void check(boolean value, String message) { if (!value) throw new AssertionError(message); }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("upgrade-presence-");
        try {
            var level = new ServerLevel(new MinecraftServer(root), "world");
            var builder = new Mob(); var seed = UUID.randomUUID();
            check(HiveFocusGame.infect(level, seed, builder, new BlockPos(0,64,0)), "own hive");
            var data = HiveEconomyStore.attachExisting(level); var hive = data.starter(seed).plan().hive();
            var pool = new BlockPos(3,64,0); level.testStates.put(pool,ModBlocks.STOMACH_POOL.get().defaultBlockState());
            level.testBlockEntities.put(pool,new StomachPoolBlockEntity());
            check(BasinEconomy.registerPhysicalFromMember(level,pool,builder),"owned pool");
            check(BasinEconomy.mayUpgradePhysical(level,pool,builder),"pool really passes economic preflight");
            var unbound = new BlockPos(5,64,0); level.testStates.put(unbound,ModBlocks.ABYSSAL_MAW.get().defaultBlockState());
            level.testBlockEntities.put(unbound,new StomachPoolBlockEntity());
            check(!HiveUpgradePresence.blocks(level,builder,List.of(unbound)),"unbound maw cannot suppress owned pool");
            check(!BasinEconomy.mayUpgradePhysical(level,unbound,builder),"unbound block is not adopted");
            var other = new Mob(); var otherSeed = UUID.randomUUID();
            check(HiveFocusGame.infect(level,otherSeed,other,new BlockPos(100,64,0)),"other hive");
            var foreign = new BlockPos(7,64,0); level.testStates.put(foreign,ModBlocks.ABYSSAL_MAW.get().defaultBlockState());
            level.testBlockEntities.put(foreign,new StomachPoolBlockEntity());
            check(BasinEconomy.registerPhysicalFromMember(level,foreign,other),"foreign maw");
            check(!HiveUpgradePresence.blocks(level,builder,List.of(unbound,foreign)),"foreign maw cannot suppress owned pool");
            check(!BasinEconomy.mayUpgradePhysical(level,foreign,builder),"foreign organ is not upgradeable by builder");
            var own = new BlockPos(9,64,0); level.testStates.put(own,ModBlocks.ABYSSAL_MAW.get().defaultBlockState());
            level.testBlockEntities.put(own,new StomachPoolBlockEntity());
            check(BasinEconomy.registerPhysicalFromMember(level,own,builder),"own maw");
            check(HiveUpgradePresence.blocks(level,builder,List.of(foreign,own)),"own existing maw still prevents duplicates");
            level.testBlockEntities.remove(own);
            check(HiveUpgradePresence.blocks(level,builder,List.of(own)),"stale own binding is uncertain and conservative");
            level.testUnloaded.add(foreign);
            check(HiveUpgradePresence.blocks(level,builder,List.of(foreign)),"unloaded entries remain unknown");
            level.testUnloaded.clear();
            check(HiveUpgradePresence.blocks(level,new Mob(),List.of(unbound)),"unbound builder keeps old conservative rule");
            check(!HiveUpgradePresence.blocks(level,builder,List.of()),"no indexed organ doesn't block");
            check(data.available(hive)==150 && data.held(hive)==0,"presence check has no ledger effects");
            var pendingId=UUID.randomUUID();
            var pending=HiveSpendJournal.Plan.initialPriceAt(pendingId,hive,HiveSpendJournal.Action.UPGRADE_ORGAN,unbound.asLong(),UUID.randomUUID());
            check(data.prepareSpendDurably(pending)==HiveSpendJournal.Result.APPLIED,"in-flight target hold");
            check(HiveUpgradePresence.blocks(level,builder,List.of(unbound)),"pending spatial claim is not treated as unowned");
            check(data.settleSpend(pendingId,HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"safe test refund");
            check(!HiveUpgradePresence.blocks(level,builder,List.of(unbound)),"refunded claim no longer blocks");
            System.out.println("HiveUpgradePresenceTest: PASS (real ownership/preflight, simulated world)");
        } finally {
            try (var paths=Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}}); }
        }
    }
}
