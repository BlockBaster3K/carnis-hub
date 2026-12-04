import com.carnis.mod.economy.*;
import com.carnis.mod.world.HiveRemainsSettlement;
import com.carnis.mod.block.entity.BiomassRemainsBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;
public final class HiveRemainsSettlementTest {
    static void check(boolean v,String m) { if(!v) throw new AssertionError(m); }
    public static void main(String[] args) throws Exception {
        var root=Files.createTempDirectory("remains-test-");
        try {
            var level=new ServerLevel(new MinecraftServer(root),"overworld");
            var eater=new Mob(); eater.testLevel=level; level.testEntities.put(eater.getUUID(),eater); UUID seed=UUID.randomUUID();
            check(HiveFocusGame.infect(level,seed,eater,new BlockPos(0,64,0)),"focus");
            var data=HiveEconomyStore.attachExisting(level); UUID hive=data.starter(seed).plan().hive();
            UUID prey=UUID.randomUUID(); var pos=new BlockPos(5,64,0);
            var state=new BlockState(); state.type=ModBlocks.BIOMASS_REMAINS.get(); level.testStates.put(pos,state);
            var remains=new BiomassRemainsBlockEntity(); level.testBlockEntities.put(pos,remains);
            check(!HiveRemainsSettlement.mayConsume(level,eater,pos) && !HiveRemainsSettlement.consume(level,eater,pos),"no provenance");
            var unbound = new Mob();
            check(!HiveRemainsSettlement.mayConsume(level, unbound, pos), "unowned eater refused");
            remains.prey=prey; remains.size=PreyYieldPolicy.Size.NORMAL;
            check(!HiveRemainsSettlement.mayConsume(level, unbound, pos) && !HiveRemainsSettlement.consume(level, unbound, pos), "proven prey not given to unowned eater");
            remains.removed=true; check(!HiveRemainsSettlement.mayConsume(level,eater,pos), "removed block entity refused"); remains.removed=false;
            int calls = net.minecraftforge.event.ForgeEventFactory.testMobGriefingCalls;
            check(HiveRemainsSettlement.mayConsume(level,eater,pos) && net.minecraftforge.event.ForgeEventFactory.testMobGriefingCalls == calls, "selection does not trigger griefing event");
            level.testUnloaded.add(pos); check(!HiveRemainsSettlement.mayConsume(level,eater,pos), "unloaded target skipped"); level.testUnloaded.clear();
            var substitute = new BiomassRemainsBlockEntity(); substitute.prey=prey; substitute.size=PreyYieldPolicy.Size.NORMAL;
            net.minecraftforge.event.ForgeEventFactory.testMobGriefingHook = () -> level.testBlockEntities.put(pos, substitute);
            try { check(!HiveRemainsSettlement.consume(level,eater,pos) && level.getBlockState(pos).is(ModBlocks.BIOMASS_REMAINS.get()), "griefing hook substitution rejected"); }
            finally { net.minecraftforge.event.ForgeEventFactory.testMobGriefingHook = null; level.testBlockEntities.put(pos, remains); }
            level.testGriefing=false; check(HiveRemainsSettlement.mayConsume(level,eater,pos) && !HiveRemainsSettlement.consume(level,eater,pos), "permission checked only at consumption"); level.testGriefing=true;
            check(data.awardPreyKill(prey,hive,PreyYieldPolicy.Size.NORMAL),"kill advance");
            level.testRemoveSucceeds=false;
            check(!HiveRemainsSettlement.consume(level,eater,pos) && data.available(hive)==155,"failed removal no credit");
            level.testRemoveSucceeds=true;
            check(HiveRemainsSettlement.consume(level,eater,pos),"successful feeding");
            check(data.available(hive)==170 && data.preyReceipt(prey).finalized(),"only remaining fifteen paid");
            var duplicate=new BlockPos(6,64,0); level.testStates.put(duplicate,state); level.testBlockEntities.put(duplicate,remains);
            check(!HiveRemainsSettlement.mayConsume(level,eater,duplicate) && !HiveRemainsSettlement.consume(level,eater,duplicate),"copied identity cannot pay twice or be selected");
            check(level.getBlockState(duplicate).is(ModBlocks.BIOMASS_REMAINS.get()),"claimed copy not consumed");
            var pool = new BlockPos(12,64,0);
            level.testBlockEntities.put(pool, new com.carnis.mod.block.entity.StomachPoolBlockEntity());
            check(BasinEconomy.registerPhysicalFromMember(level,pool,eater), "owned organ");
            var living = new net.minecraft.world.entity.animal.Cow();
            living.testLevel=level; level.testEntities.put(living.getUUID(), living);
            var target = com.carnis.mod.world.DigestionSettlement.mark(level,pool,living);
            check(target != null && hive.equals(target.hive()), "organ owns target without nearby heart");
            living.alive=false; living.pose=net.minecraft.world.entity.Pose.DYING;
            check(com.carnis.mod.world.DigestionSettlement.complete(level,living,target,false), "pool credits organ account");
            check(data.available(hive)==200, "pool cow credits thirty");
            check(!com.carnis.mod.world.DigestionSettlement.complete(level,living,target,true), "pool and maw cannot both credit");
            // A foreign kill advance belongs to the original hive and cannot be targeted by another.
            var foreign = new Mob(); foreign.testLevel=level; level.testEntities.put(foreign.getUUID(),foreign); UUID otherSeed = UUID.randomUUID();
            check(HiveFocusGame.infect(level, otherSeed, foreign, new BlockPos(100,64,0)), "other focus");
            UUID otherHive = data.starter(otherSeed).plan().hive(), otherPrey = UUID.randomUUID();
            var foreignPos = new BlockPos(40,64,0); var foreignRemains = new BiomassRemainsBlockEntity();
            foreignRemains.prey = otherPrey; foreignRemains.size = PreyYieldPolicy.Size.NORMAL;
            level.testStates.put(foreignPos, state); level.testBlockEntities.put(foreignPos, foreignRemains);
            check(data.awardPreyKill(otherPrey, otherHive, PreyYieldPolicy.Size.NORMAL), "foreign advance");
            check(!HiveRemainsSettlement.mayConsume(level, eater, foreignPos) && HiveRemainsSettlement.mayConsume(level, foreign, foreignPos), "owner-specific target filtering");
            // Pending promotion freezes the account; do not destroy remains before a doomed credit.
            check(data.credit(hive, 300), "promotion funds");
            long parent = new BlockPos(80,64,0).asLong(); UUID parentId = UUID.randomUUID();
            check(data.bindBlock(parent,parentId,hive,HiveOwnership.BlockKind.HEART), "promotion parent");
            var promotion = new HivePromotionJournal.Plan(UUID.randomUUID(), hive, parent, parentId,
                    new BlockPos(81,64,0).asLong(), UUID.randomUUID(), new BlockPos(82,64,0).asLong(), UUID.randomUUID(), UUID.randomUUID(), 200);
            check(data.preparePromotionDurably(promotion) == HivePromotionJournal.Result.APPLIED, "pending promotion");
            check(!com.carnis.mod.economy.TissueBufferEconomy.legacyMutationAllowed(level, BlockPos.of(promotion.firstPosition())),
                    "pending promotion cells fenced from legacy infection");
            var frozenPos = new BlockPos(45,64,0); var frozen = new BiomassRemainsBlockEntity();
            frozen.prey = UUID.randomUUID(); frozen.size = PreyYieldPolicy.Size.NORMAL;
            level.testStates.put(frozenPos, state); level.testBlockEntities.put(frozenPos, frozen);
            check(!HiveRemainsSettlement.mayConsume(level,eater,frozenPos) && !HiveRemainsSettlement.consume(level,eater,frozenPos)
                    && level.getBlockState(frozenPos).is(ModBlocks.BIOMASS_REMAINS.get()), "frozen hive cannot remove remains");
            System.out.println("HiveRemainsSettlementTest: PASS (stubbed world and NBT)");
        } finally {
            net.minecraftforge.event.ForgeEventFactory.testMobGriefingHook = null;
            try (var paths=Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch(Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
