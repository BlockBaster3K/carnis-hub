import com.carnis.mod.economy.HiveEconomyData;
import com.carnis.mod.economy.HiveMemberBindings;
import com.carnis.mod.economy.HiveMemberBindings.Result;
import com.carnis.mod.economy.HiveNodeIdentity;
import com.carnis.mod.economy.HiveOwnership;
import com.carnis.mod.entity.HivemindLinkedMob;
import net.minecraft.nbt.Tag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Path;
import java.util.UUID;
public final class HiveMemberBindingsTest {
    static final class Linked extends Mob implements HivemindLinkedMob { }
    static void check(boolean v,String s) { if (!v) throw new AssertionError(s); }
    public static void main(String[] args) {
        MinecraftServer server=new MinecraftServer(Path.of(".")); ServerLevel level=new ServerLevel(server,"overworld");
        HiveEconomyData data=HiveEconomyData.emptyImage(); UUID hive=UUID.randomUUID(), other=UUID.randomUUID();
        data.createHive(hive,100); data.createHive(other,100); Linked member=new Linked(); UUID id=member.getUUID();
        check(HiveMemberBindings.bindLoaded(level,id,hive,data)==Result.UNAVAILABLE,"not loaded");
        level.testEntities.put(id,member);
        check(HiveMemberBindings.bindLoaded(level,id,UUID.randomUUID(),data)==Result.UNKNOWN_HIVE,"unknown hive");
        check(HiveMemberBindings.bindLoaded(level,id,hive,data)==Result.BOUND,"bind");
        check(hive.equals(HiveNodeIdentity.readEntity(member.getPersistentData(),id).hive()),"NBT bound");
        check(data.entity(id).hive().equals(hive) && data.entity(id).kind()==HiveOwnership.EntityKind.MEMBER,"indexed");
        check(HiveMemberBindings.bindLoaded(level,id,hive,data)==Result.BOUND,"repeat");
        check(HiveMemberBindings.bindLoaded(level,id,other,data)==Result.CONFLICT,"no reassignment");
        Linked child=new Linked(); level.testEntities.put(child.getUUID(),child);
        check(HiveMemberBindings.inheritFromMember(level,id,child.getUUID(),data)==Result.BOUND,"explicit inheritance");
        check(hive.equals(data.entity(child.getUUID()).hive()),"child same hive");
        check(HiveMemberBindings.inheritFromMember(level,UUID.randomUUID(),child.getUUID(),data)==Result.SOURCE_UNTRUSTED,"unloaded source");
        check(HiveMemberBindings.inheritFromMember(level,id,id,data)==Result.SOURCE_UNTRUSTED,"self is not lineage");
        Linked broken=new Linked(); level.testEntities.put(broken.getUUID(),broken);
        broken.getPersistentData().put("carnis:economy_hive",new Tag());
        check(HiveMemberBindings.bindLoaded(level,broken.getUUID(),hive,data)==Result.INVALID_IDENTITY,"corrupt tag");
        check(data.entity(broken.getUUID())==null,"corrupt not indexed");
        Linked occupied=new Linked(); level.testEntities.put(occupied.getUUID(),occupied);
        check(data.bindEntity(occupied.getUUID(),other,HiveOwnership.EntityKind.MEMBER),"preexisting owner");
        check(HiveMemberBindings.bindLoaded(level,occupied.getUUID(),hive,data)==Result.CONFLICT,"index conflict");
        check(!HiveNodeIdentity.readEntity(occupied.getPersistentData(),occupied.getUUID()).isBound(),"conflict does not mutate member");
        Mob foreign=new Mob(); level.testEntities.put(foreign.getUUID(),foreign);
        check(HiveMemberBindings.bindLoaded(level,foreign.getUUID(),hive,data)==Result.UNAVAILABLE,"non-member");
        server.sameThread=false;
        try { HiveMemberBindings.bindLoaded(level,id,hive,data); throw new AssertionError("wrong thread"); } catch (IllegalStateException expected) { }
        System.out.println("HiveMemberBindingsTest: PASS (stubbed members and NBT)");
    }
}
