import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.block.entity.NervePillarBlockEntity;
import com.carnis.mod.block.entity.NerveDomeCoreBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;
public final class DomeEconomyTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    static NervePillarBlockEntity createPillar(ServerLevel level, PulsingHeartBlockEntity heart, BlockPos pos) {
        HeartOrganEconomyTest.site(level,pos);
        var ticket = HeartOrganEconomy.begin(level, heart, pos, HeartOrganEconomy.Kind.PILLAR);
        check(ticket != null, "pillar hold");
        check(HeartOrganEconomy.start(level,heart,pos,ticket), "pillar start");
        var pillar = new NervePillarBlockEntity(); level.testStates.put(pos, ModBlocks.NERVE_PILLAR.get().defaultBlockState());
        level.testBlockEntities.put(pos, pillar);
        check(HeartOrganEconomy.bindPlaced(level, heart, pos, ticket), "pillar bind");
        check(HeartOrganEconomy.settle(level, pos, ticket, true, false), "pillar commit");
        return pillar;
    }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("dome-economy-");
        try {
            var level = new ServerLevel(new MinecraftServer(root), "overworld");
            var heartPos = new BlockPos(0,64,0); var heart = new PulsingHeartBlockEntity(heartPos);
            level.testStates.put(heartPos, ModBlocks.PULSING_HEART.get().defaultBlockState()); level.testBlockEntities.put(heartPos, heart);
            check(HiveHeartExperiment.activate(level, heartPos).startsWith("OK "), "heart");
            var data = HiveEconomyStore.attachExisting(level); UUID hive = heart.economicHiveId();
            check(data.credit(hive, 500), "fund"); Mob builder = new Mob(), stranger = new Mob();
            check(HiveFocusGame.bindProduced(level, hive, builder), "builder owner");
            var pos = new BlockPos(10,64,10); var pillar = createPillar(level, heart, pos); UUID old = pillar.economicInstanceId();
            check(!DomeEconomy.mayUpgrade(level, pos, stranger), "unbound builder rejected");
            var edge = pos.offset(2,0,2); level.testUnloaded.add(edge);
            check(!DomeEconomy.mayUpgrade(level, pos, builder), "unknown neighboring core is not loaded"); level.testUnloaded.clear();
            level.testStates.put(edge, ModBlocks.NERVE_DOME_CORE.get().defaultBlockState());
            check(!DomeEconomy.mayUpgrade(level, pos, builder), "shared-shell core rejected"); level.testStates.remove(edge);
            var shell = pos.offset(1,0,1); level.testStates.put(shell, ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(!DomeEconomy.mayUpgrade(level, pos, builder), "obstructed shell rejected"); level.testStates.remove(shell);
            level.testStates.put(shell, ModBlocks.FLESH_VEINS.get().defaultBlockState());
            check(!DomeEconomy.mayUpgrade(level, pos, builder), "missing vein entity denied");
            level.testBlockEntities.put(shell,new com.carnis.mod.block.entity.FleshVeinsBlockEntity());
            check(DomeEconomy.mayUpgrade(level, pos, builder), "unbound legacy vein is eligible");
            check(DomeShellFence.legacyAllowed(level,shell), "legacy automatic ring accepts a real unbound vein");
            var foreign = new com.carnis.mod.block.entity.FleshVeinsBlockEntity();
            check(foreign.bindEconomicIdentity(UUID.randomUUID(),UUID.randomUUID()), "foreign identity set");
            var legacy=level.testBlockEntities.put(shell,foreign);
            check(!DomeEconomy.mayUpgrade(level,pos,builder) && !DomeShellFence.legacyAllowed(level,shell), "foreign or unverified bound vein rejected");
            level.testBlockEntities.put(shell,legacy);
            check(!DomeShellFence.autoSuppressed(level,pos), "normal automatic callback enabled");
            try {
                DomeShellFence.withManualShells(level,pos,()-> {
                    check(DomeShellFence.autoSuppressed(level,pos) && !DomeShellFence.autoSuppressed(level,edge), "scope limited to one core");
                    DomeShellFence.withManualShells(level,edge,()->{ check(DomeShellFence.autoSuppressed(level,pos) && DomeShellFence.autoSuppressed(level,edge), "nested scopes"); return true; });
                    throw new IllegalStateException("injected");
                });
            } catch (IllegalStateException expected) { }
            check(!DomeShellFence.autoSuppressed(level,pos), "scope cleaned after exception");
            var adjacent = shell.relative(net.minecraft.core.Direction.UP);
            var adjacentClaim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,adjacent.asLong(),UUID.randomUUID());
            check(data.beginSpend(adjacentClaim)==HiveSpendJournal.Result.APPLIED && !DomeEconomy.mayUpgrade(level,pos,builder)
                    && !DomeShellFence.legacyAllowed(level,shell), "neighbour claim protects callbacks");
            check(data.settleSpend(adjacentClaim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED, "release neighbour");
            var claim = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), hive, HiveSpendJournal.Action.INFECT_BLOCK, shell.asLong(), UUID.randomUUID());
            check(data.beginSpend(claim) == HiveSpendJournal.Result.APPLIED && !DomeEconomy.mayUpgrade(level,pos,builder), "claimed shell skipped");
            check(data.settleSpend(claim.transaction(), HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT) == HiveSpendJournal.Result.APPLIED, "release shell");
            var first = DomeEconomy.begin(level, pos, builder); check(first != null && data.held(hive) == 120, "hold 120");
            var disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            var plan = disk.spend(first.tx()).plan();
            check(plan.action() == HiveSpendJournal.Action.UPGRADE_DOME && plan.targetPosition() == pos.asLong()
                    && old.equals(plan.targetInstance()) && DomeEconomy.newInstance(first.tx()).equals(DomeEconomy.newInstance(plan.transaction())), "durable identity plan");
            check(!DomeEconomy.settle(level, pos, first, false, false), "rollback without no-world proof held");
            check(DomeEconomy.settle(level, pos, first, false, true), "pre-action refund");
            var ticket = DomeEconomy.begin(level, pos, builder); check(ticket != null, "retry");
            level.testBlockEntities.put(shell,new com.carnis.mod.block.entity.FleshVeinsBlockEntity());
            check(!DomeEconomy.start(level,pos,builder,ticket), "same-state replacement of vein entity rejected before action");
            level.testBlockEntities.put(shell,legacy);
            var fakePillar=new NervePillarBlockEntity();
            level.testBlockEntities.put(pos,fakePillar);
            check(!DomeEconomy.start(level,pos,builder,ticket), "replaced pillar rejected before action");
            level.testBlockEntities.put(pos,pillar);
            check(DomeEconomy.start(level,pos,builder,ticket), "start dome");
            PillarEconomy.removed(level, pos); level.testStates.put(pos, ModBlocks.NERVE_DOME_CORE.get().defaultBlockState());
            var core = new NerveDomeCoreBlockEntity(); level.testBlockEntities.put(pos, core);
            check(DomeEconomy.acceptCore(level,pos,builder,ticket), "accept physical core");
            check(DomeEconomy.canPlaceShell(level,pos,shell,builder,ticket), "legacy vein allowed under own hold");
            level.testBlockEntities.put(shell,foreign);
            check(!DomeEconomy.canPlaceShell(level,pos,shell,builder,ticket), "callback replacement with foreign vein is not overwritten");
            level.testBlockEntities.put(shell,legacy);
            var swappedCore=new NerveDomeCoreBlockEntity(); level.testBlockEntities.put(pos,swappedCore);
            check(!DomeEconomy.canPlaceShell(level,pos,shell,builder,ticket), "callback core replacement rejected");
            level.testBlockEntities.put(pos,core);
            var firstShell=pos.offset(-1,0,-1);
            check(DomeEconomy.canPlaceShell(level,pos,firstShell,builder,ticket), "first shell permitted");
            level.testSetHook=()->level.testBlockEntities.put(shell,foreign);
            check(level.setBlockAndUpdate(firstShell,ModBlocks.NERVE_DOME_SHELL.get().defaultBlockState()), "simulated shell placement");
            level.testSetHook=null;
            check(DomeEconomy.acceptShell(level,pos,firstShell,builder,ticket), "first shell recorded");
            check(!DomeEconomy.canPlaceShell(level,pos,shell,builder,ticket), "placement callback swapped future vein");
            level.testBlockEntities.put(shell,legacy);
            level.testStates.put(firstShell,new BlockState());
            check(!DomeEconomy.canPlaceShell(level,pos,shell,builder,ticket), "callback damage to earlier shell stops further placement");
            level.testStates.put(firstShell,ModBlocks.NERVE_DOME_SHELL.get().defaultBlockState());
            for (int x:new int[]{-1,1}) for (int z:new int[]{-1,1}) {
                var cell=pos.offset(x,0,z); if (cell.equals(firstShell)) continue;
                check(DomeEconomy.canPlaceShell(level,pos,cell,builder,ticket), "each shell prechecked");
                level.testBlockEntities.remove(cell); level.testStates.put(cell,ModBlocks.NERVE_DOME_SHELL.get().defaultBlockState());
                check(DomeEconomy.acceptShell(level,pos,cell,builder,ticket), "each shell accepted");
            }
            level.testStates.put(shell, new BlockState());
            check(!DomeEconomy.bindBuilt(level, pos, builder, ticket) && !DomeEconomy.settle(level, pos, ticket, true, false), "incomplete dome cannot bind or commit");
            level.testStates.put(shell, ModBlocks.NERVE_DOME_SHELL.get().defaultBlockState());
            check(!DomeEconomy.bindBuilt(level, pos, stranger, ticket), "only owning builder may bind");
            check(DomeEconomy.bindBuilt(level, pos, builder, ticket), "bind complete dome");
            check(core.economicInstanceId().equals(DomeEconomy.newInstance(ticket.tx())) && !core.economicInstanceId().equals(old), "new planned identity");
            check(DomeEconomy.settle(level, pos, ticket, true, false) && data.available(hive) == 430, "success charged once");
            check(!DomeEconomy.settle(level, pos, ticket, true, false), "duplicate settlement rejected");
            check(DomeEconomy.binding(level, pos) != null, "complete identity verified");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(ticket.tx()).state() == HiveSpendJournal.State.COMMITTED
                    && disk.block(pos.asLong()).instance().equals(core.economicInstanceId()), "commit persisted");
            level.testStates.put(shell, new BlockState());
            check(DomeEconomy.binding(level, pos) == null, "damaged shape inactive");
            level.testStates.put(shell, ModBlocks.NERVE_DOME_SHELL.get().defaultBlockState());
            DomeEconomy.removed(level, pos); check(data.block(pos.asLong()) == null, "matching core removal clears index");

            var pendingPos = new BlockPos(30,64,30); var pendingPillar = createPillar(level, heart, pendingPos);
            var pending = DomeEconomy.begin(level, pendingPos, builder); check(pending != null, "pending hold");
            check(DomeEconomy.start(level,pendingPos,builder,pending), "start pending");
            PillarEconomy.removed(level, pendingPos); level.testStates.put(pendingPos, ModBlocks.NERVE_DOME_CORE.get().defaultBlockState());
            level.testBlockEntities.put(pendingPos, new NerveDomeCoreBlockEntity());
            // Simulate world restoration; this does not reverse external callbacks or restore the economic index.
            level.testStates.put(pendingPos, ModBlocks.NERVE_PILLAR.get().defaultBlockState()); level.testBlockEntities.put(pendingPos, pendingPillar);
            check(!DomeEconomy.settle(level, pendingPos, pending, false, false) && data.held(hive) == 120, "partial attempt remains held");
            var anotherPos = new BlockPos(50,64,50); createPillar(level, heart, anotherPos);
            check(!DomeEconomy.mayUpgrade(level, anotherPos, builder) && DomeEconomy.begin(level, anotherPos, builder) == null,
                    "same hive cannot select or retry unresolved dome elsewhere");
            disk = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(pending.tx()).state() == HiveSpendJournal.State.HELD && disk.hasPendingSpend(hive, HiveSpendJournal.Action.UPGRADE_DOME), "unknown persists");
            System.out.println("DomeEconomyTest: PASS (stubbed world; simulated callback results, fake NBT)");
        } finally {
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
