import com.carnis.mod.entity.FleshAmalgamEntity;
import com.carnis.mod.entity.ai.AmalgamBiomassFeast;
import com.carnis.mod.world.HiveRemainsSettlement;
import net.minecraft.server.level.ServerLevel;
public final class AmalgamBiomassFeastTest {
    static void check(boolean b, String m) { if (!b) throw new AssertionError(m); }
    public static void main(String[] args) {
        var level = new ServerLevel(); var boss = new FleshAmalgamEntity(); var feast = new AmalgamBiomassFeast(boss);
        feast.tick(level); check(boss.heals==0 && HiveRemainsSettlement.attempts==0, "no eligible remains");
        HiveRemainsSettlement.candidate=true; feast = new AmalgamBiomassFeast(boss);
        feast.tick(level); check(boss.heals==0 && HiveRemainsSettlement.attempts==1 && boss.ready==0, "failed settlement cannot heal or start cooldown");
        HiveRemainsSettlement.succeeds=true; feast = new AmalgamBiomassFeast(boss);
        feast.tick(level); check(boss.heals==1 && boss.ready==1100 && HiveRemainsSettlement.attempts==2, "successful settlement heals once");
        boss.health=10; feast.tick(level); check(boss.heals==1 && HiveRemainsSettlement.attempts==2, "cooldown gate");
        level.time=1100; boss.valid=false; feast.tick(level); check(boss.heals==1, "target gate");
        System.out.println("AmalgamBiomassFeastTest: PASS (stubbed settlement and world)");
    }
}
