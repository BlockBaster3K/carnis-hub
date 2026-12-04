import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.entity.CerebralNexusEntity;
import com.carnis.mod.economy.HivePromotionObserver;
import com.carnis.mod.economy.HivePromotionJournal;
import com.carnis.mod.economy.PromotionEvidence.Observation;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Path;
import java.util.UUID;
public final class HivePromotionObserverTest {
    static void check(boolean v,String s) { if (!v) throw new AssertionError(s); }
    static void heart(ServerLevel l, BlockPos pos, UUID hive, UUID id) {
        BlockState state = new BlockState(); state.heart=true; l.testStates.put(pos,state);
        PulsingHeartBlockEntity entity = new PulsingHeartBlockEntity(pos); entity.hive=hive; entity.instance=id;
        l.testBlockEntities.put(pos,entity);
    }
    public static void main(String[] args) {
        MinecraftServer server=new MinecraftServer(Path.of(".")); ServerLevel level=new ServerLevel(server,"overworld");
        UUID hive=UUID.randomUUID(), parent=UUID.randomUUID(), a=UUID.randomUUID(), b=UUID.randomUUID(), nexus=UUID.randomUUID();
        BlockPos p=new BlockPos(-2,64,4), pa=new BlockPos(-1,64,4), pb=new BlockPos(0,64,4);
        var plan=new HivePromotionJournal.Plan(UUID.randomUUID(), hive, p.asLong(),parent,pa.asLong(),a,pb.asLong(),b,nexus,200);
        heart(level,p,hive,parent);
        var original=HivePromotionObserver.observe(level,plan);
        check(original.parent()==Observation.MATCH && original.first()==Observation.ABSENT_CONFIRMED
                && original.nexus()==Observation.UNKNOWN && original.livePattern()==HivePromotionObserver.LivePattern.UNKNOWN, "missing nexus is unknown");
        level.testUnloaded.add(pa);
        check(HivePromotionObserver.observe(level,plan).first()==Observation.UNKNOWN, "unloaded not absent");
        level.testUnloaded.clear(); level.testStates.remove(p); level.testBlockEntities.remove(p);
        heart(level,pa,hive,a); heart(level,pb,hive,b);
        CerebralNexusEntity n=new CerebralNexusEntity(); n.hive=hive; level.testEntities.put(nexus,n);
        var transformed=HivePromotionObserver.observe(level,plan);
        check(transformed.livePattern()==HivePromotionObserver.LivePattern.TRANSFORMED, "live pattern only");
        ((PulsingHeartBlockEntity)level.testBlockEntities.get(pb)).instance=UUID.randomUUID();
        check(HivePromotionObserver.observe(level,plan).second()==Observation.CONFLICT, "wrong instance");
        n.hive=UUID.randomUUID(); check(HivePromotionObserver.observe(level,plan).nexus()==Observation.CONFLICT, "wrong owner");
        level.testEntities.remove(nexus);
        check(HivePromotionObserver.observe(level,plan).nexus()==Observation.UNKNOWN, "disappeared nexus unknown");
        server.sameThread=false;
        try { HivePromotionObserver.observe(level,plan); throw new AssertionError("wrong thread"); } catch (IllegalStateException expected) { }
        System.out.println("HivePromotionObserverTest: PASS (live objects on stubs; no durability proof)");
    }
}
