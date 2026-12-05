import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;
public final class EyeEconomyTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    static final class Eye implements EconomicEye {
        private HiveNodeIdentity id = HiveNodeIdentity.unboundBlock();
        boolean removed;
        public boolean economicEyeRemoved() { return removed; }
        public boolean economicIdentityValid() { return id.isValid(); }
        public UUID economicHiveId() { return id.hive(); }
        public UUID economicInstanceId() { return id.instance(); }
        public boolean bindEconomicIdentity(UUID hive, UUID instance) { return id.bind(hive, instance); }
    }
    public static void main(String[] args) throws Exception {
        var root = Files.createTempDirectory("eye-economy-");
        try {
            var level = new ServerLevel(new MinecraftServer(root), "overworld");
            Mob builder = new Mob(), foreign = new Mob(); UUID seed = UUID.randomUUID(), other = UUID.randomUUID();
            check(HiveFocusGame.infect(level, seed, builder, new BlockPos(0,64,0)), "hive");
            check(HiveFocusGame.infect(level, other, foreign, new BlockPos(100,64,0)), "foreign hive");
            var data = HiveEconomyStore.attachExisting(level); UUID hive = data.starter(seed).plan().hive();
            check(data.credit(hive, 400), "fund account");
            var pos = new BlockPos(5,64,0); var original = new Eye();
            level.testStates.put(pos, ModBlocks.HIVE_EYE.get().defaultBlockState()); level.testBlockEntities.put(pos, original);
            check(EyeEconomy.bindFromMember(level, pos, builder), "register eye");
            UUID originalId = EyeEconomy.binding(level, pos).instance();
            original.removed = true;
            check(EyeEconomy.binding(level, pos) == null, "removed eye is rejected via mod-owned bridge");
            original.removed = false;
            check(EyeEconomy.binding(level, pos) != null, "live eye remains available");
            check(EyeEconomy.mayUpgrade(level, pos, builder) && !EyeEconomy.mayUpgrade(level, pos, foreign), "owner only");
            var obstruct = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), hive, HiveSpendJournal.Action.INFECT_BLOCK, pos.asLong(), UUID.randomUUID());
            check(data.beginSpend(obstruct) == HiveSpendJournal.Result.APPLIED && !EyeEconomy.mayUpgrade(level,pos,builder), "claimed eye skipped");
            check(data.settleSpend(obstruct.transaction(), HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT) == HiveSpendJournal.Result.APPLIED, "clear claim");
            UUID drain=UUID.randomUUID(); check(data.tryReserve(hive,drain,451,TreasuryLedger.Priority.GROWTH), "reserve funds");
            check(!EyeEconomy.mayUpgrade(level,pos,builder), "reserve floor blocks selection");
            check(data.refund(drain) && EyeEconomy.mayUpgrade(level,pos,builder), "funds restored");
            var tx = EyeEconomy.beginUpgrade(level, pos, builder);
            check(tx != null && data.available(hive) == 430 && data.held(hive) == 120, "upgrade hold");
            var durable = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(durable.spend(tx.tx()).plan().targetInstance().equals(originalId)
                    && durable.spend(tx.tx()).plan().targetPosition() == pos.asLong(), "upgrade target persisted before change");
            check(EyeEconomy.settleUpgrade(level, pos, tx, false) && data.available(hive) == 550, "no-change refund");
            var upgrade = EyeEconomy.beginUpgrade(level, pos, builder); check(upgrade != null, "upgrade again");
            EyeEconomy.removed(level, pos);
            var upgraded = new Eye(); level.testStates.put(pos, ModBlocks.ALL_SEEING_EYE.get().defaultBlockState()); level.testBlockEntities.put(pos, upgraded);
            check(EyeEconomy.bindFromMember(level, pos, builder), "new eye binding");
            check(EyeEconomy.settleUpgrade(level, pos, upgrade, true) && data.available(hive) == 430, "success charged");
            check(!EyeEconomy.binding(level, pos).instance().equals(originalId), "new instance");
            level.testBlockEntities.put(pos, original); EyeEconomy.removed(level, pos); level.testBlockEntities.put(pos, upgraded);
            check(EyeEconomy.binding(level, pos) != null, "old delayed removal ignored");
            level.testSpawn = true; Mob light = new Mob();
            check(EyeEconomy.reinforce(level, pos, light, HiveSpendJournal.Action.REINFORCEMENT_LIGHT) == EyeEconomy.ReinforcementResult.SPAWNED, "successful spawn");
            check(data.available(hive) == 405 && hive.equals(HiveFocusGame.memberHive(level, light)), "same hive and cost 25");
            Mob heavy = new Mob(); check(EyeEconomy.reinforce(level, pos, heavy, HiveSpendJournal.Action.REINFORCEMENT_HEAVY) == EyeEconomy.ReinforcementResult.SPAWNED, "heavy");
            check(data.available(hive) == 370, "heavy costs 35");
            Mob amalgam = new Mob(); check(EyeEconomy.reinforce(level, pos, amalgam, HiveSpendJournal.Action.AMALGAM) == EyeEconomy.ReinforcementResult.SPAWNED, "amalgam");
            check(data.available(hive) == 170, "amalgam costs 200");
            level.testSpawnThrows = true; Mob uncertain = new Mob();
            check(EyeEconomy.reinforce(level, pos, uncertain, HiveSpendJournal.Action.REINFORCEMENT_LIGHT)
                    == EyeEconomy.ReinforcementResult.UNCERTAIN, "exception is uncertain");
            check(data.held(hive) == 25 && data.available(hive) == 145, "insertion exception retains hold");
            var pending = data.spendEntries().stream().filter(e -> uncertain.getUUID().equals(e.plan().targetInstance())).findFirst().orElseThrow();
            durable = HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(durable.spend(pending.plan().transaction()).state() == HiveSpendJournal.State.HELD
                    && durable.spend(pending.plan().transaction()).plan().targetPosition() == pos.asLong(), "pending child and position survive reload");
            level.testSpawnThrows = false;
            check(EyeEconomy.reinforce(level, pos, new Mob(), HiveSpendJournal.Action.REINFORCEMENT_LIGHT) == EyeEconomy.ReinforcementResult.SKIPPED, "uncertain position blocks retries");
            level.testBlockEntities.put(pos, new Eye());
            check(EyeEconomy.binding(level, pos) == null && !EyeEconomy.bindFromMember(level, pos, builder), "unbound replacement cannot inherit");
            var pos2 = new BlockPos(8,64,0); var uncertainEye = new Eye();
            level.testStates.put(pos2, ModBlocks.HIVE_EYE.get().defaultBlockState()); level.testBlockEntities.put(pos2, uncertainEye);
            check(EyeEconomy.bindFromMember(level, pos2, builder), "second eye");
            var unclear = EyeEconomy.beginUpgrade(level, pos2, builder); check(unclear != null, "second upgrade hold");
            level.testStates.put(pos2, ModBlocks.ALL_SEEING_EYE.get().defaultBlockState());
            check(!EyeEconomy.settleUpgrade(level, pos2, unclear, false) && data.held(hive) == 145, "wrong block state cannot prove rollback");
            System.out.println("EyeEconomyTest: PASS (stubbed world, fake NBT; no Forge spawn hooks)");
        } finally {
            try (var paths = Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
