import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.world.LegacyFeedingSettlement;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Path;
public final class LegacyFeedingSettlementTest {
    static void check(boolean v,String m) { if(!v) throw new AssertionError(m); }
    public static void main(String[] args) {
        ServerLevel l = new ServerLevel(new MinecraftServer(Path.of(".")),"overworld"); Mob mob = new Mob(); BlockPos pos = new BlockPos(1,2,3);
        l.testStates.put(pos, ModBlocks.BIOMASS_REMAINS.get().defaultBlockState());
        check(!LegacyFeedingSettlement.removeRemains(l,mob,null),"null refused");
        check(!LegacyFeedingSettlement.removeRemains(l,mob,pos),"unproven player-placed remains refused");
        var remains = new com.carnis.mod.block.entity.BiomassRemainsBlockEntity();
        remains.prey = java.util.UUID.randomUUID(); remains.size = com.carnis.mod.economy.PreyYieldPolicy.Size.NORMAL;
        l.testBlockEntities.put(pos, remains);
        check(!LegacyFeedingSettlement.removeRemains(l,mob,pos),"even proven prey is not claimed by unbound legacy eater");
        check(l.getBlockState(pos).is(ModBlocks.BIOMASS_REMAINS.get()),"legacy path does not remove");
        System.out.println("LegacyFeedingSettlementTest: PASS (legacy path fail-closed; stubbed world)");
    }
}
