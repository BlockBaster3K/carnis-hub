import com.carnis.mod.economy.*;
import net.minecraft.core.BlockPos;
import java.nio.file.Files;
import java.util.UUID;
public final class DomeClaimsTest {
    static void check(boolean v, String m) { if (!v) throw new AssertionError(m); }
    public static void main(String[] args) throws Exception {
        var dir = Files.createTempDirectory("dome-claims-");
        try {
            UUID hive = UUID.randomUUID(), other = UUID.randomUUID(), heart = UUID.randomUUID();
            var image = HiveEconomyData.emptyImage(); image.createHive(hive,0); image.credit(hive,1000);
            image.createHive(other,0); image.credit(other,1000);
            var parent = new BlockPos(20,64,20); image.bindBlock(parent.asLong(), heart, other, HiveOwnership.BlockKind.HEART);
            var file = dir.resolve("economy.dat"); var data = HiveEconomyData.bootstrapNew(file, image);
            var negative = new BlockPos(-170,-20,-35);
            var negativePlan = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), hive, HiveSpendJournal.Action.UPGRADE_DOME,
                    negative.asLong(), UUID.randomUUID());
            var claimed = java.util.Arrays.stream(HiveSpendJournal.positions(negativePlan)).boxed().collect(java.util.stream.Collectors.toSet());
            check(claimed.size() == 5 && claimed.contains(negative.asLong())
                    && claimed.contains(negative.offset(-1,0,-1).asLong()) && claimed.contains(negative.offset(1,0,1).asLong()),
                    "negative coordinates round-trip and claim diagonals");
            var core = new BlockPos(0,64,0); var shell = core.offset(1,0,1);
            var dome = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), hive, HiveSpendJournal.Action.UPGRADE_DOME, core.asLong(), UUID.randomUUID());
            var prior = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), other, HiveSpendJournal.Action.INFECT_BLOCK, shell.asLong(), UUID.randomUUID());
            var discounted = new HiveSpendJournal.Plan(UUID.randomUUID(), hive, HiveSpendJournal.Action.UPGRADE_DOME,
                    1, core.asLong(), UUID.randomUUID());
            check(data.beginSpend(discounted) == HiveSpendJournal.Result.CONFLICT, "dome discount rejected");
            check(data.prepareSpendDurably(prior) == HiveSpendJournal.Result.APPLIED, "reserve shell first");
            check(data.beginSpend(dome) == HiveSpendJournal.Result.CONFLICT, "dome cannot overlap pending shell");
            check(data.settleSpend(prior.transaction(), HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT) == HiveSpendJournal.Result.APPLIED, "release shell");
            check(data.prepareSpendDurably(dome) == HiveSpendJournal.Result.APPLIED, "dome claim");
            var saved = HiveEconomyData.openExisting(file);
            for (long cell : HiveSpendJournal.positions(dome)) {
                var competing = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), other, HiveSpendJournal.Action.INFECT_BLOCK, cell, UUID.randomUUID());
                check(data.beginSpend(competing) == HiveSpendJournal.Result.CONFLICT, "each core/shell position claimed");
                check(saved.beginSpend(competing) == HiveSpendJournal.Result.CONFLICT, "claim survives reload");
            }
            var promotion = new HivePromotionJournal.Plan(UUID.randomUUID(), other, parent.asLong(), heart,
                    shell.asLong(), UUID.randomUUID(), new BlockPos(30,64,30).asLong(), UUID.randomUUID(), UUID.randomUUID(), 200);
            check(data.beginPromotion(promotion) == HivePromotionJournal.Result.CONFLICT, "promotion cannot claim pending shell");
            check(data.settleSpend(dome.transaction(), HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT) == HiveSpendJournal.Result.APPLIED, "release dome");
            check(data.beginPromotion(promotion) == HivePromotionJournal.Result.APPLIED, "promotion first");
            var another = HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(), hive, HiveSpendJournal.Action.UPGRADE_DOME, core.asLong(), UUID.randomUUID());
            check(data.beginSpend(another) == HiveSpendJournal.Result.CONFLICT, "dome cannot claim promotion's shell");
            try { HiveSpendJournal.Plan.initialPrice(UUID.randomUUID(), hive, HiveSpendJournal.Action.UPGRADE_DOME); throw new AssertionError("dome lacks target"); }
            catch (IllegalArgumentException expected) { }
            System.out.println("DomeClaimsTest: PASS (five-cell claim, journal and fake NBT)");
        } finally {
            try (var paths = Files.walk(dir)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
