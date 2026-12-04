import com.carnis.mod.economy.PreyClassifier;
import com.carnis.mod.economy.PreyClassifier.Reason;
import com.carnis.mod.economy.PreyYieldPolicy.Size;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.animal.horse.AbstractHorse;
import java.util.UUID;
public final class PreyClassifierTest {
    static class Owned extends Mob implements OwnableEntity { public UUID owner; public UUID getOwnerUUID() { return owner; } }
    static void check(boolean v,String s) { if(!v) throw new AssertionError(s); }
    public static void main(String[] args) {
        check(PreyClassifier.classify(new LivingEntity()).reason()==Reason.NOT_MOB,"nonmob");
        Mob m=new Mob(); check(PreyClassifier.classify(m).size()==Size.NORMAL,"default normal");
        m.testType.tags.add(PreyClassifier.SMALL); check(PreyClassifier.classify(m).size()==Size.SMALL,"small tag");
        m.testType.tags.add(PreyClassifier.LARGE); check(PreyClassifier.classify(m).reason()==Reason.AMBIGUOUS_TAGS,"overlap rejects");
        m.testType.tags.add(PreyClassifier.EXCLUDED); check(PreyClassifier.classify(m).reason()==Reason.EXCLUDED,"exclusion wins");
        m.hive=true; check(PreyClassifier.classify(m).reason()==Reason.HIVE,"hive excluded");
        m.hive=false; m.baby=true; check(PreyClassifier.classify(m).reason()==Reason.BABY,"baby excluded");
        TamableAnimal tame=new TamableAnimal(); tame.tame=true; check(PreyClassifier.classify(tame).reason()==Reason.OWNED,"tamed");
        AbstractHorse horse=new AbstractHorse(); horse.tame=true; check(PreyClassifier.classify(horse).reason()==Reason.OWNED,"tamed horse");
        Owned owned=new Owned(); owned.owner=UUID.randomUUID(); check(PreyClassifier.classify(owned).reason()==Reason.OWNED,"owner");
        Mob large=new Mob(); large.testType.tags.add(PreyClassifier.LARGE); check(PreyClassifier.classify(large).size()==Size.LARGE,"large tag");
        System.out.println("PreyClassifierTest: PASS (stubbed entity tags)");
    }
}
