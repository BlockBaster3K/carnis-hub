import com.carnis.mod.block.entity.StomachPoolBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.world.DigestionSettlement;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.animal.Cow;
import java.nio.file.Files;
import java.util.UUID;
public final class PreyDurabilityTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static <T extends net.minecraft.world.entity.LivingEntity> T register(ServerLevel l,T e){e.testLevel=l;l.testEntities.put(e.getUUID(),e);return e;}
 static void dead(Cow c){c.alive=false;c.pose=Pose.DYING;}
 public static void main(String[]args)throws Exception{
  var root=Files.createTempDirectory("prey-durable-");
  try {
   var unbound=HiveEconomyData.emptyImage();var h=UUID.randomUUID();unbound.createHive(h,0);unbound.credit(h,100);var p=UUID.randomUUID();
   try{unbound.awardPreyKillDurably(p,h,PreyYieldPolicy.Size.NORMAL);throw new AssertionError("unbound kill allowed");}catch(IllegalStateException expected){}
   try{unbound.consumePreyDurably(p,h,PreyYieldPolicy.Size.NORMAL,PreyYieldPolicy.Method.POOL);throw new AssertionError("unbound consumption allowed");}catch(IllegalStateException expected){}
   check(unbound.available(h)==100 && unbound.preyReceipt(p)==null,"unbound image cannot mutate");
   var level=new ServerLevel(new MinecraftServer(root),"overworld");var member=new Mob();var seed=UUID.randomUUID();
   check(HiveFocusGame.infect(level,seed,member,new BlockPos(0,64,0)),"hive");var data=HiveEconomyStore.attachExisting(level);var hive=data.starter(seed).plan().hive();
   var pool=new BlockPos(6,64,0);level.testBlockEntities.put(pool,new StomachPoolBlockEntity());check(BasinEconomy.registerPhysicalFromMember(level,pool,member),"bound pool");
   var cow=register(level,new Cow());var target=DigestionSettlement.mark(level,pool,cow);dead(cow);
   check(DigestionSettlement.complete(level,cow,target,false),"pool receipt");var file=root.resolve("data/carnis_hive_economy_v6.dat");
   var disk=HiveEconomyData.openExisting(file);check(disk.preyReceipt(cow.getUUID()).finalized() && disk.available(hive)==180,"pool success persisted without manual save");
   check(!DigestionSettlement.complete(level,cow,target,true),"pool maw repeat denied");
   NbtIo.failWrites=true;
   try {
    check(!data.consumePreyDurably(cow.getUUID(),hive,PreyYieldPolicy.Size.NORMAL,PreyYieldPolicy.Method.MAW)
        && !data.awardPreyKillDurably(cow.getUUID(),hive,PreyYieldPolicy.Size.NORMAL) && !data.isWriteFailed(),"duplicate receipt does not trigger a write");
   } finally {NbtIo.failWrites=false;}
   var acid=register(level,new Cow());dead(acid);check(BasinEconomy.consumePrey(level,pool,acid,PreyYieldPolicy.Method.BASIN),"basin accounting");
   disk=HiveEconomyData.openExisting(file);check(disk.preyReceipt(acid.getUUID()).finalized() && disk.available(hive)==210,"basin success persisted");
   var maw=register(level,new Cow());var mawTarget=DigestionSettlement.mark(level,pool,maw);dead(maw);
   check(DigestionSettlement.complete(level,maw,mawTarget,true),"maw receipt");disk=HiveEconomyData.openExisting(file);
   check(disk.preyReceipt(maw.getUUID()).finalized() && disk.available(hive)==250,"maw success persisted");
   var uncertain=register(level,new Cow());var uncertainTarget=DigestionSettlement.mark(level,pool,uncertain);dead(uncertain);
   NbtIo.failWrites=true;try{check(!DigestionSettlement.complete(level,uncertain,uncertainTarget,false),"write failure does not report consumption");}finally{NbtIo.failWrites=false;}
   check(!uncertain.getPersistentData().getBoolean("carnis:digestion_biomass_awarded") && data.isWriteFailed() && data.preyReceipt(uncertain.getUUID()).finalized(),"no completion tag and quarantine on uncertain write");
   var old=HiveEconomyData.openExisting(file);check(old.preyReceipt(uncertain.getUUID())==null && old.available(hive)==250,"pre-rename failure keeps old receipt image");
   check(!DigestionSettlement.complete(level,uncertain,uncertainTarget,false),"quarantine blocks automatic retry");
   System.out.println("PreyDurabilityTest: PASS (real digestion and accounting; stubbed world, fake NBT)");
  }finally{NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
