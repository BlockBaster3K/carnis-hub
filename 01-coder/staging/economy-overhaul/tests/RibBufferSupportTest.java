import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;

public final class RibBufferSupportTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 public static void main(String[]args)throws Exception{
  var root=Files.createTempDirectory("rib-buffer-support-");
  try{
   var types=new ModBlocks.Entry[]{ModBlocks.CALCIFIED_STONE,ModBlocks.VEINED_SOIL,ModBlocks.NECROTIC_LOG,ModBlocks.SPORE_MEMBRANE_LEAVES,ModBlocks.POROUS_BONE_BLOCK};
   for(var axis:RibEconomy.Axis.values())for(int k=0;k<types.length;k++){
    var f=ReinfectBufferEconomyTest.fixture(root,"receipt-"+axis+k,types[k],Direction.NORTH);
    var l=f.level();var data=f.data();var own=new Mob();var foreign=new Mob();check(HiveFocusGame.bindProduced(l,f.hive(),own),"own member");
    var otherSeed=UUID.randomUUID();check(HiveFocusGame.infect(l,otherSeed,foreign,new BlockPos(100,64,0)),"foreign member");
    check(data.credit(f.hive(),400),"fund");var support=f.target();var pos=support.above().offset(axis==RibEconomy.Axis.X?-2:0,0,axis==RibEconomy.Axis.Z?-2:0);
    var savedState=l.getBlockState(support);var savedEntity=(HiveStructureBlockEntity)l.getBlockEntity(support);
    RibEconomyTest.site(l,pos);l.testStates.put(support,savedState);l.testBlockEntities.put(support,savedEntity);
    check(f.hive().equals(TissueBufferEconomy.owner(l,support)),"actual committed absorption");
    check(RibEconomy.mayBuild(l,pos,own,axis) && !RibEconomy.mayBuild(l,pos,foreign,axis),"own allowed foreign denied "+axis+" "+k);
    var tag=savedEntity.saveForTest();var bad=types[(k+1)%types.length].defaultBlockState();l.testStates.put(support,bad);
    check(!RibEconomy.mayBuild(l,pos,own,axis),"receipt cannot authenticate different family");l.testStates.put(support,savedState);
    var t=RibEconomy.begin(l,pos,own,axis);check(t!=null && RibEconomy.start(l,pos,own,t),"own claim exempt");
    RibEconomyTest.placePaid(l,pos,axis,own,t);
    check(RibEconomy.bindBuilt(l,pos,own,t) && RibEconomy.finish(l,pos,own,t),"build on confirmed buffer");
    var copy=support.offset(20,0,0);l.testStates.put(copy,savedState);var copied=new HiveStructureBlockEntity();copied.loadForTest(tag);l.testBlockEntities.put(copy,copied);
    check(TissueBufferEconomy.owner(l,copy)==null && BufferSupportEconomy.capture(l,copy,f.hive(),null)==null,"copied NBT cannot transfer ownership");
   }
   for(var axis:RibEconomy.Axis.values()){
    var e=new RibFleshSupportTest.Env(new MinecraftServer(root),"cases-"+axis,axis);var p=e.support(1);
    e.level.testStates.put(p,ModBlocks.VEINED_SOIL.get().defaultBlockState());var legacy=new HiveStructureBlockEntity();e.level.testBlockEntities.put(p,legacy);
    check(e.may(),"unbound legacy buffer accepted");var malformed=new CompoundTag();malformed.putUUID("carnis:economy_hive",e.hive);legacy.loadForTest(malformed);
    check(!e.may(),"malformed denied");legacy=new HiveStructureBlockEntity();e.level.testBlockEntities.put(p,legacy);
    check(legacy.bindEconomicBuffer(e.hive,UUID.randomUUID())&&!e.may(),"unproven buffer denied");legacy=new HiveStructureBlockEntity();e.level.testBlockEntities.put(p,legacy);
    var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),e.foreign,HiveSpendJournal.Action.INFECT_BLOCK,p.asLong(),UUID.randomUUID());
    check(e.data.beginSpend(claim)==HiveSpendJournal.Result.APPLIED&&!e.may(),"claim denied");
    check(e.data.settleSpend(claim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release");
    var before=e.begin();check(before!=null,"before hold");var clone=new HiveStructureBlockEntity();clone.loadForTest(legacy.saveForTest());e.level.testBlockEntities.put(p,clone);
    check(!e.start(before) && RibEconomy.cancelBeforeStart(e.level,e.pos,before) && e.data.held(e.hive)==0,"replace before start refunded");
    var during=e.begin();check(during!=null && e.start(during),"during start");RibEconomyTest.placeOne(e.level,e.pos,axis,e.builder,during,-2);
    var replacement=new HiveStructureBlockEntity();replacement.loadForTest(clone.saveForTest());e.level.testBlockEntities.put(p,replacement);
    check(!RibEconomy.canPlacePart(e.level,e.pos,e.builder,during,-1)&&!RibEconomy.cancelBeforeStart(e.level,e.pos,during)&&e.data.held(e.hive)==100,"post-start replacement holds");
    var disk=HiveEconomyData.openExisting(root.resolve("cases-"+axis+"/data/carnis_hive_economy_v6.dat"));
    check(disk.held(e.hive)==100&&disk.claimsSpendPosition(p.asLong()),"hold durable");
    var bind=new RibFleshSupportTest.Env(new MinecraftServer(root),"buffer-bind-"+axis,axis);
    var bindPos=bind.support(-1);bind.level.testStates.put(bindPos,ModBlocks.CALCIFIED_STONE.get().defaultBlockState());bind.level.testBlockEntities.put(bindPos,new HiveStructureBlockEntity());
    var b=bind.begin();check(b!=null && bind.start(b),"buffer bind start");bind.place(b);bind.level.testBlockEntities.put(bindPos,new HiveStructureBlockEntity());
    check(!RibEconomy.bindBuilt(bind.level,bind.pos,bind.builder,b) && bind.data.held(bind.hive)==100,"buffer swap prevents binding");
    var end=new RibFleshSupportTest.Env(new MinecraftServer(root),"buffer-end-"+axis,axis);
    var endPos=end.support(1);end.level.testStates.put(endPos,ModBlocks.POROUS_BONE_BLOCK.get().defaultBlockState());end.level.testBlockEntities.put(endPos,new HiveStructureBlockEntity());
    var t=end.begin();check(t!=null && end.start(t),"buffer finish start");end.place(t);check(RibEconomy.bindBuilt(end.level,end.pos,end.builder,t),"bind before buffer swap");
    end.level.testBlockEntities.put(endPos,new HiveStructureBlockEntity());check(!RibEconomy.finish(end.level,end.pos,end.builder,t) && end.data.held(end.hive)==100,"buffer swap prevents settlement");
    var transition=new RibFleshSupportTest.Env(new MinecraftServer(root),"transition-"+axis,axis);var tr=transition.begin();check(tr!=null && transition.start(tr),"nonbuffer started");
    var target=transition.support(-1);transition.level.testStates.put(target,ModBlocks.VEINED_SOIL.get().defaultBlockState());transition.level.testBlockEntities.put(target,new HiveStructureBlockEntity());
    check(!RibEconomy.canPlacePart(transition.level,transition.pos,transition.builder,tr,-2),"new buffer cannot bypass snapshot");
   }
   System.out.println("RibBufferSupportTest: PASS (real absorption receipts, stubbed world and callbacks)");
  }finally{NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
