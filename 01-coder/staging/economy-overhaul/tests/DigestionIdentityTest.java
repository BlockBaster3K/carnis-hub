import com.carnis.mod.block.entity.StomachPoolBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.world.DigestionSettlement;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.animal.Cow;
import java.nio.file.Files;
import java.util.UUID;

public final class DigestionIdentityTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static <T extends LivingEntity> T register(ServerLevel l,T e){e.testLevel=l;l.testEntities.put(e.getUUID(),e);return e;}
 static void dead(LivingEntity e){e.alive=false;e.pose=Pose.DYING;}
 public static void main(String[] args)throws Exception{
  var root=Files.createTempDirectory("digestion-identity-");
  try{
   var server=new MinecraftServer(root); var level=new ServerLevel(server,"overworld");
   var builder=register(level,new Mob()); var seed=UUID.randomUUID(); check(HiveFocusGame.infect(level,seed,builder,new BlockPos(0,64,0)),"focus");
   var data=HiveEconomyStore.attachExisting(level); var hive=data.starter(seed).plan().hive();
   var pos=new BlockPos(8,64,0); var organ=new StomachPoolBlockEntity(); level.testBlockEntities.put(pos,organ);
   check(BasinEconomy.registerPhysicalFromMember(level,pos,builder),"registered organ");

   var live=register(level,new Cow()); check(!BasinEconomy.consumePrey(level,pos,live),"living prey not credited");
   var bogus=new Cow();bogus.testLevel=level;check(DigestionSettlement.mark(level,pos,bogus)==null,"unregistered prey not marked");
   var v=register(level,new Cow()); var t=DigestionSettlement.mark(level,pos,v);check(t!=null,"marked");
   var another=register(level,new Cow());dead(another);check(!DigestionSettlement.complete(level,another,t,false),"ticket cannot be used on another animal");
   var otherLevel=new ServerLevel(server,"other");dead(v);check(!DigestionSettlement.complete(otherLevel,v,t,false),"ticket cannot be used in another level");
   var impostor=new Cow();impostor.uuid=v.uuid;register(level,impostor);
   check(!DigestionSettlement.complete(level,v,t,false),"replacement victim rejected");
   check(!BasinEconomy.consumePrey(level,pos,v),"direct accounting rejects replaced victim");
   check(data.preyReceipt(v.getUUID())==null,"no receipt on replaced victim");

   var u=register(level,new Cow());var tu=DigestionSettlement.mark(level,pos,u);dead(u);level.testEntities.remove(u.getUUID());
   check(!DigestionSettlement.complete(level,u,tu,true),"unloaded victim rejected");
   var moved=register(level,new Cow());var tm=DigestionSettlement.mark(level,pos,moved);dead(moved);moved.testLevel=otherLevel;
   check(!DigestionSettlement.complete(level,moved,tm,false),"victim transferred to another level rejected");
   var changed=register(level,new Cow());var tc=DigestionSettlement.mark(level,pos,changed);dead(changed);changed.uuid=UUID.randomUUID();
   check(!DigestionSettlement.complete(level,changed,tc,false),"changed victim UUID rejected");

   var cow=register(level,new Cow()); var target=DigestionSettlement.mark(level,pos,cow); dead(cow);
   var copied=new StomachPoolBlockEntity();check(copied.bindEconomicIdentity(hive,organ.economicInstanceId()),"copied source identity");level.testBlockEntities.put(pos,copied);
   check(!DigestionSettlement.complete(level,cow,target,false),"replaced organ with copied identity rejected");
   check(data.available(hive)==150 && data.preyReceipt(cow.getUUID())==null,"rejected cases did not credit");
   level.testBlockEntities.put(pos,organ);check(DigestionSettlement.complete(level,cow,target,false),"unchanged source and prey paid");
   check(data.available(hive)==180 && data.preyReceipt(cow.getUUID()).finalized(),"correct payout and receipt");
   System.out.println("DigestionIdentityTest: PASS (real settlement and accounting; stubbed world, fake NBT)");
  }finally{try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
