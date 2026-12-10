import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import com.carnis.mod.block.entity.FleshVeinsBlockEntity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.Blocks;
import java.nio.file.Files;
import java.util.UUID;
public final class OrganGrowthBudgetTest {
 static void check(boolean v,String s){if(!v)throw new AssertionError(s);}
 static void ground(ServerLevel l, BlockPos p){l.testStates.put(p,Blocks.DIRT.defaultBlockState());}
 public static void main(String[] args)throws Exception {
  var root=Files.createTempDirectory("organ-budget-");try {
   var l=new ServerLevel(new MinecraftServer(root),"world");var mob=new Mob();mob.testLevel=l;l.testEntities.put(mob.getUUID(),mob);
   var source=UUID.randomUUID();check(HiveFocusGame.infect(l,source,mob,new BlockPos(0,64,0)),"focus");
   var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(source).plan().hive();
   var hp=new BlockPos(0,65,0);var heart=new PulsingHeartBlockEntity(hp);
   l.testStates.put(hp,ModBlocks.PULSING_HEART.get().defaultBlockState());l.testBlockEntities.put(hp,heart);
   check(HiveFocusGame.mature(l,mob,heart),"mature heart");
   heart.testOrganSavings=50; var pos=new BlockPos(2,64,0);ground(l,pos);
   check(!OrganGrowthBudget.allows(l,data,hive,5),"150 preserves reserve 100 plus pending organ 50");
   check(!SeedFleshEconomy.seed(l,mob,pos,l.getBlockState(pos)) && data.available(hive)==150 && l.getBlockEntity(pos)==null,"real seed path cannot spend earmarked money");
   check(data.credit(hive,10),"income");check(SeedFleshEconomy.seed(l,mob,pos,l.getBlockState(pos)) && data.available(hive)==155,"only surplus is spent");
   var second=new BlockPos(3,64,0);ground(l,second);
   heart.testOrganSavings=0;check(SeedFleshEconomy.seed(l,mob,second,l.getBlockState(second)) && data.available(hive)==150,"no feasible site releases the extra floor");
   var third=new BlockPos(4,64,0);ground(l,third);heart.testOrganSavings=50;
   check(!SeedBufferEconomy.seed(l,mob,third,l.getBlockState(third),ModBlocks.VEINED_SOIL.get().defaultBlockState(),()->true),"paid host-to-buffer honors savings");
   var veinPos=new BlockPos(6,65,0);var target=veinPos.below();var solid=new net.minecraft.world.level.block.state.BlockState();solid.type=new Object();solid.solid=true;l.testStates.put(target,solid);
   var veinState=ModBlocks.FLESH_VEINS.get().defaultBlockState();veinState.testFace=Direction.DOWN;
   check(VeinGrowthEconomy.grow(l,pos,veinPos,Direction.DOWN,veinState,()->true),"zero-cost vein still grows");
   veinState.testTier=4;((FleshVeinsBlockEntity)l.getBlockEntity(veinPos)).setAbsorptionPending(true);
   var buffer=ModBlocks.VEINED_SOIL.get().defaultBlockState();
   check(AbsorbBufferEconomy.convert(l,veinPos,Direction.DOWN,l.getBlockState(target),buffer,()->true),"zero-cost absorption continues");
   check(!ReinfectBufferEconomy.convert(l,veinPos,Direction.DOWN,buffer,ModBlocks.LIVING_FLESH.get().defaultBlockState(),()->true),"paid reinfection honors savings");
   heart.testOrganSavings=0;
   l.testSetHook=()->{l.testStates.remove(veinPos);l.testBlockEntities.remove(veinPos);};
   check(ReinfectBufferEconomy.convert(l,veinPos,Direction.DOWN,buffer,ModBlocks.LIVING_FLESH.get().defaultBlockState(),()->true),"reinfection resumes when site unavailable");
   l.testSetHook=null;
   var loaded=HiveEconomyData.openExisting(root.resolve("world/data/carnis_hive_economy_v6.dat"));
   check(loaded.heartPositions(hive).contains(hp.asLong()),"heart lookup restored from journal");
   var hp2=new BlockPos(20,65,0);var heart2=new PulsingHeartBlockEntity(hp2);var instance2=UUID.randomUUID();
   check(data.bindBlock(hp2.asLong(),instance2,hive,HiveOwnership.BlockKind.HEART) && heart2.bindEconomicIdentity(hive,instance2),"second heart binding");
   l.testStates.put(hp2,ModBlocks.PULSING_HEART.get().defaultBlockState());l.testBlockEntities.put(hp2,heart2);
   heart.testOrganSavings=30;heart2.testOrganSavings=20;
   check(OrganGrowthBudget.allows(l,data,hive,5),"two hearts use maximum, not sum");
   heart2.testOrganSavings=50;check(!OrganGrowthBudget.allows(l,data,hive,5),"second larger floor protects hive");
   l.testUnloaded.add(hp2);check(OrganGrowthBudget.allows(l,data,hive,5),"unloaded second heart excluded");l.testUnloaded.clear();
   var otherHive=UUID.randomUUID();var otherPos=new BlockPos(30,65,0);var otherId=UUID.randomUUID();var otherHeart=new PulsingHeartBlockEntity(otherPos);
   check(data.createHive(otherHive,100) && data.bindBlock(otherPos.asLong(),otherId,otherHive,HiveOwnership.BlockKind.HEART)
        && otherHeart.bindEconomicIdentity(otherHive,otherId),"foreign heart binding");
   otherHeart.testOrganSavings=999;l.testStates.put(otherPos,ModBlocks.PULSING_HEART.get().defaultBlockState());l.testBlockEntities.put(otherPos,otherHeart);
   heart2.testOrganSavings=0;check(OrganGrowthBudget.allows(l,data,hive,5),"foreign heart excluded");
   heart.testOrganSavings=50;l.testUnloaded.add(hp);check(OrganGrowthBudget.allows(l,data,hive,5),"unloaded heart does not create an assumed site");l.testUnloaded.clear();
   l.testStates.put(hp,Blocks.DIRT.defaultBlockState());check(OrganGrowthBudget.allows(l,data,hive,5),"mismatched heart never reserves another hive funds");
   System.out.println("OrganGrowthBudgetTest: PASS (real journal and seed path; simulated heart viability/world)");
  }finally{try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
