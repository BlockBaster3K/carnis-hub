import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.*;
import java.util.UUID;

public final class SeedBufferEconomyTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static BlockState ground(ServerLevel l,BlockPos p){var s=new BlockState();s.type=new Object();s.solid=true;l.testStates.put(p,s);return s;}
 public static void main(String[] args)throws Exception {
  Path root=Files.createTempDirectory("seed-buffer-");
  try {
   var level=new ServerLevel(new MinecraftServer(root),"overworld"); var mob=new Mob();var source=UUID.randomUUID();
   check(HiveFocusGame.infect(level,source,mob,new BlockPos(0,64,0)),"host focus");
   var data=HiveEconomyStore.attachExisting(level);var hive=data.starter(source).plan().hive();
   var types=new ModBlocks.Entry[]{ModBlocks.VEINED_SOIL,ModBlocks.CALCIFIED_STONE,ModBlocks.POROUS_BONE_BLOCK,ModBlocks.NECROTIC_LOG,ModBlocks.SPORE_MEMBRANE_LEAVES};
   for(int i=0;i<types.length;i++){
    var pos=new BlockPos(3+i*3,64,0);var old=ground(level,pos);var replacement=types[i].get().defaultBlockState();
    check(!SeedBufferEconomy.seed(level,new Mob(),pos,old,replacement,()->true),"foreign host rejected");
    check(!SeedBufferEconomy.seed(level,mob,pos,old,replacement,()->false),"mapping guard rejects");
    check(SeedBufferEconomy.seed(level,mob,pos,old,replacement,()->true),"seed buffer "+i);
    check(hive.equals(TissueBufferEconomy.owner(level,pos)),"receipt proves owner and kind");
    var buffer=(HiveStructureBlockEntity)level.getBlockEntity(pos);var nbt=buffer.saveForTest();
    var copy=new BlockPos(3+i*3,64,10); level.testStates.put(copy,replacement);var clone=new HiveStructureBlockEntity();clone.loadForTest(nbt);level.testBlockEntities.put(copy,clone);
    check(TissueBufferEconomy.owner(level,copy)==null,"copied receipt rejected");
   }
   check(data.available(hive)==125,"five paid seed buffers");
   var soil=new BlockPos(3,64,0);
   var ownSupport=new BlockPos(6,64,0); var attached=ownSupport.above();
   var attachedState=ModBlocks.FLESH_VEINS.get().defaultBlockState();attachedState.testFace=Direction.DOWN;
   level.testSetHook=()->check(data.claimsSpendPosition(soil.asLong()) && data.claimsSpendPosition(ownSupport.asLong()),"source and support claimed during placement");
   check(VeinGrowthEconomy.grow(level,soil,attached,Direction.DOWN,attachedState,()->true),"real ledger allows vein attached to same-hive buffer");
   level.testSetHook=null;check(hive.equals(VeinGrowthEconomy.owner(level,attached)),"buffer-supported vein receipt");
   var veinPos=new BlockPos(5,65,0);var support=veinPos.below();ground(level,support);
   var veinState=ModBlocks.FLESH_VEINS.get().defaultBlockState();veinState.testFace=Direction.DOWN;
   check(VeinGrowthEconomy.grow(level,soil,veinPos,Direction.DOWN,veinState,()->true),"seed soil can bootstrap a verified vein");
   var vein=(FleshVeinsBlockEntity)level.getBlockEntity(veinPos);veinState.testTier=4;vein.setAbsorptionPending(true);
   var buffer=ModBlocks.VEINED_SOIL.get().defaultBlockState();
   check(AbsorbBufferEconomy.convert(level,veinPos,Direction.DOWN,level.getBlockState(support),buffer,()->true),"t4 makes a buffer");
   veinState.testTier=3;
   check(!ReinfectBufferEconomy.convert(level,veinPos,Direction.DOWN,buffer,ModBlocks.LIVING_FLESH.get().defaultBlockState(),()->true),"t3 cannot buy out buffer");
   veinState.testTier=4;
   level.testSetHook=()->{level.testStates.put(veinPos,new BlockState());level.testBlockEntities.remove(veinPos);};
   check(ReinfectBufferEconomy.convert(level,veinPos,Direction.DOWN,buffer,ModBlocks.LIVING_FLESH.get().defaultBlockState(),()->true),"t4 pays for buffer to flesh");level.testSetHook=null;
   check(hive.equals(SeedFleshEconomy.owner(level,support)),"final flesh owner confirmed");
   var fragile=new BlockPos(9,65,0);var fragileSupport=fragile.below();
   check(TissueBufferEconomy.owner(level,fragileSupport).equals(hive),"owned support for replacement test");
   var fragileState=ModBlocks.FLESH_VEINS.get().defaultBlockState();fragileState.testFace=Direction.DOWN;
   var oldSupport=(HiveStructureBlockEntity)level.getBlockEntity(fragileSupport);var clonedSupport=new HiveStructureBlockEntity();clonedSupport.loadForTest(oldSupport.saveForTest());
   level.testSetHook=()->level.testBlockEntities.put(fragileSupport,clonedSupport);
   check(!VeinGrowthEconomy.grow(level,soil,fragile,Direction.DOWN,fragileState,()->true),"support entity substitution cannot settle even with copied identity");
   level.testSetHook=null;check(data.hasPendingVeinGrowth(hive) && data.claimsSpendPosition(fragileSupport.asLong()),"uncertain support remains fenced");
   var fail=new BlockPos(25,64,0);var old=ground(level,fail);level.testSetBlockSucceeds=false;
   check(!SeedBufferEconomy.seed(level,mob,fail,old,buffer,()->true),"failed set");level.testSetBlockSucceeds=true;
   check(data.hasPendingSpend(hive,HiveSpendJournal.Action.SEED_BUFFER) && data.claimsSeedPosition(fail.asLong()),"ambiguous set stays fenced");
   var loaded=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
   check(loaded.claimsSeedPosition(fail.asLong()) && loaded.hasPendingSpend(hive,HiveSpendJournal.Action.SEED_BUFFER),"hold restored");
   System.out.println("SeedBufferEconomyTest: PASS (stub world and durable journal)");
  } finally {try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
