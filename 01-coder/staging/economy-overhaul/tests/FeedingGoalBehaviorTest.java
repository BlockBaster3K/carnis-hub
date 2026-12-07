import java.util.UUID;
import com.carnis.mod.entity.ai.CarnisFeedingGoal;
import com.carnis.mod.block.entity.BiomassRemainsBlockEntity;
import com.carnis.mod.world.HiveRemainsSettlement;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.core.BlockPos;

/** Actual goal with a simulated scheduler/world; settlement eligibility is mocked separately. */
public final class FeedingGoalBehaviorTest {
    static void check(boolean ok, String message) { if (!ok) throw new AssertionError(message); }
    static void order(Mob m, UUID prey, double x, double y, double z) {
        m.tag.putUUID(CarnisFeedingGoal.PREY, prey); m.tag.putInt(CarnisFeedingGoal.DEADLINE, 0);
        m.tag.putDouble(CarnisFeedingGoal.X, x); m.tag.putDouble(CarnisFeedingGoal.Y, y); m.tag.putDouble(CarnisFeedingGoal.Z, z);
    }
    static void run(CarnisFeedingGoal g, Mob m, int ticks) {
        check(g.canUse(), "goal starts"); g.start();
        for (int i=0; i<ticks && g.canContinueToUse(); i++) { m.tickCount++; g.tick(); }
    }
    public static void main(String[] args) {
        var world = new ServerLevel(); var mob = new Mob(); mob.world=world;
        mob.x=-17.5; mob.y=73; mob.z=619.5;
        UUID prey=UUID.randomUUID(), other=UUID.randomUUID();
        var correct=new BlockPos(-17,73,620); var wrong=new BlockPos(-18,73,619);
        world.blocks.put(correct,new BiomassRemainsBlockEntity(prey,correct));
        world.blocks.put(wrong,new BiomassRemainsBlockEntity(other,wrong));
        order(mob,prey,-17.2916,73,619.9306);
        var goal=new CarnisFeedingGoal(mob); run(goal,mob,101);
        check(mob.tag.getInt(CarnisFeedingGoal.ASSIMILATED)==1,"adjacent actual cell with matching prey consumed");
        check(world.blocks.containsKey(wrong) && !world.blocks.containsKey(correct),"neighbor belonging to another prey untouched");
        // Already lying remains are discoverable without a new kill.
        world.time=200; var goal2=new CarnisFeedingGoal(mob); run(goal2,mob,101);
        check(mob.tag.getInt(CarnisFeedingGoal.ASSIMILATED)==2 && !world.blocks.containsKey(wrong),"passive scan and second receipt");
        UUID missing=UUID.randomUUID(); var bad=new BlockPos(-17,73,620);
        var invalid=new BiomassRemainsBlockEntity(UUID.randomUUID(),bad); invalid.eligible=false; world.blocks.put(bad,invalid);
        order(mob,missing,-17.2916,73,619.9306); var goal3=new CarnisFeedingGoal(mob); run(goal3,mob,45);
        check(!mob.tag.contains(CarnisFeedingGoal.DEADLINE) && world.blocks.containsKey(bad),"missing prey cancelled, no unrelated/ineligible consumption");
        check(mob.tag.getInt(CarnisFeedingGoal.ASSIMILATED)==2 && HiveRemainsSettlement.consumed==2,"no reward for rejected target");
        var valid=new BiomassRemainsBlockEntity(UUID.randomUUID(),bad); world.blocks.put(bad,valid);
        order(mob,valid.id,-16.5,73.5,620.5); var goal4=new CarnisFeedingGoal(mob); run(goal4,mob,25);
        check(mob.tag.getInt(CarnisFeedingGoal.DEADLINE)>0,"feeding started");
        mob.target=new Mob(); check(!goal4.canContinueToUse(),"live combat target interrupts"); goal4.stop();
        check(mob.tag.getInt(CarnisFeedingGoal.DEADLINE)==0,"interrupted meal restarts animation timer"); mob.target=null;
        run(goal4,mob,101); check(mob.tag.getInt(CarnisFeedingGoal.ASSIMILATED)==3,"interrupted meal can resume");
        order(mob,UUID.randomUUID(),0,73,0); world.loaded=false;
        check(!goal4.canUse() && !mob.tag.contains(CarnisFeedingGoal.DEADLINE),"unloaded task cannot block gestation forever");
        System.out.println("FeedingGoalBehaviorTest: PASS");
    }
}
