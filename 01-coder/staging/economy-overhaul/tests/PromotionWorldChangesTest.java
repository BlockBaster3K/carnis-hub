import com.carnis.mod.world.PromotionWorldChanges;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.entity.BlockEntity;
public final class PromotionWorldChangesTest {
    static void check(boolean b,String s) { if (!b) throw new AssertionError(s); }
    public static void main(String[] args) {
        var level = new ServerLevel(); var a = new BlockPos(1); var b = new BlockPos(2);
        var c = new BlockPos(3); var stone = new BlockState("stone", false);
        var organ = new BlockState("organ", true); var air = new BlockState("air", false);
        level.states.put(a,stone); level.states.put(b,organ); level.states.put(c,stone);
        var entity = new BlockEntity(); entity.value = 42; level.entities.put(b,entity);
        var changes = new PromotionWorldChanges(level);
        check(changes.set(a,stone),"unchanged capture");
        check(changes.set(b,air),"remove BE");
        check(changes.capture(c),"capture same state");
        // Simulate a later external registration replacing a previously unchanged ring cell.
        level.setBlock(c, organ, 3);
        check(changes.rollback(),"restore all");
        check(level.getBlockState(a).equals(stone) && level.getBlockState(c).equals(stone),"captured unchanged cells restored");
        check(level.getBlockState(b).equals(organ) && level.getBlockEntity(b).value == 42,"BE snapshot restored");
        var unchanged = new PromotionWorldChanges(level); check(!unchanged.unchanged(b), "uncaptured is not proof");
        check(unchanged.capture(b) && unchanged.unchanged(b), "captured state and BE unchanged");
        level.getBlockEntity(b).value = 99; check(!unchanged.unchanged(b), "intervening BE change detected");
        level.getBlockEntity(b).value = 42; check(unchanged.unchanged(b), "BE snapshot matches again");
        level.states.put(b, air); check(!unchanged.unchanged(b), "intervening state change detected");
        level.states.put(b, organ);
        var uncertain = new PromotionWorldChanges(level); check(uncertain.set(a,air),"mutate");
        level.failWrites.add(a); check(!uncertain.rollback(),"failed restoration uncertain");
        level.failWrites.clear(); var unloaded = new PromotionWorldChanges(level); check(unloaded.set(a,stone),"mutate before unload");
        level.unloaded.add(a); check(!unloaded.rollback(),"unloaded is not confirmed rollback");
        // Simulate onPlace automatically creating a second part, and multipart onRemove
        // removing the base when the tip is restored first.
        var base = new BlockPos(10); var tip = new BlockPos(11);
        var whip = new BlockState("whip", false); var whipTip = new BlockState("tip", false);
        level.states.put(base,air); level.states.put(tip,air);
        var multipart = new PromotionWorldChanges(level);
        check(multipart.capture(base) && multipart.capture(tip), "capture both before onPlace");
        level.afterWrite = (p,s) -> {
            if (p.equals(base) && s.equals(whip)) level.states.put(tip,whipTip);
            if (p.equals(tip) && s.equals(air) && level.getBlockState(base).equals(whip)) level.states.put(base,air);
        };
        check(multipart.set(base,whip) && level.getBlockState(tip).equals(whipTip), "callback created tip");
        check(multipart.rollback() && level.getBlockState(base).equals(air) && level.getBlockState(tip).equals(air), "callback-mutated captured cell restored");
        level.afterWrite = null;
        level.states.put(base,air); level.states.put(tip,air);
        var destabilized = new PromotionWorldChanges(level);
        check(destabilized.capture(base) && destabilized.capture(tip) && destabilized.set(base,whip), "capture callback fixture");
        level.states.put(tip,whipTip);
        level.afterWrite = (p,s) -> { if (p.equals(base) && s.equals(air)) level.states.put(tip,whipTip); };
        check(!destabilized.rollback(), "later callback changing already restored tip cannot report success");
        level.afterWrite = null;
        // Fence updates can legitimately alter connection properties during setBlock.
        var fencePos = new BlockPos(20); var fenceDefault = new BlockState("fence:none", false);
        var fenceConnected = new BlockState("fence:connected", false); level.states.put(fencePos, air);
        var fenceChange = new PromotionWorldChanges(level); check(fenceChange.capture(fencePos), "capture fence cell");
        level.afterWrite = (p,s) -> { if (p.equals(fencePos) && s.equals(fenceDefault)) level.states.put(p,fenceConnected); };
        check(fenceChange.setMatching(fencePos,fenceDefault,s -> s.id().startsWith("fence:")), "dynamic connection accepted");
        check(level.getBlockState(fencePos).equals(fenceConnected), "actual connected state kept");
        var wrongPos=new BlockPos(21); level.states.put(wrongPos,air); var wrong=new PromotionWorldChanges(level); check(wrong.capture(wrongPos),"capture wrong cell");
        level.afterWrite = (p,s) -> { if (p.equals(wrongPos)) level.states.put(p,stone); };
        check(!wrong.setMatching(wrongPos,fenceDefault,s -> s.id().startsWith("fence:")), "different callback block rejected");
        level.afterWrite=null;
        System.out.println("PromotionWorldChangesTest: PASS (stubbed world and simulated callbacks; no chunk persistence)");
    }
}
