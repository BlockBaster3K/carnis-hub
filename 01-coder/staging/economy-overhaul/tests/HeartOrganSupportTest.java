import com.carnis.mod.block.entity.*;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;

public final class HeartOrganSupportTest {
 static void check(boolean b,String m){if(!b)throw new AssertionError(m);}
 static class Env {
  final ServerLevel l; final BlockPos hp=new BlockPos(0,64,0), target=new BlockPos(-15,65,-7), support=target.below();
  final PulsingHeartBlockEntity heart; final Mob own=new Mob(),other=new Mob(); final HiveEconomyData data; final UUID hive,foreign; final HeartOrganEconomy.Kind kind;
  Env(MinecraftServer server,String dim,HeartOrganEconomy.Kind kind)throws Exception{
   l=new ServerLevel(server,dim);this.kind=kind;heart=HeartOrganEconomyTest.heart(l,hp);data=HiveEconomyStore.attachExisting(l);hive=heart.economicHiveId();
   check(data.credit(hive,500)&&HiveFocusGame.bindProduced(l,hive,own),"fund and bind");var seed=UUID.randomUUID();
   check(HiveFocusGame.infect(l,seed,other,new BlockPos(100,64,0)),"foreign hive");foreign=data.starter(seed).plan().hive();
   HeartOrganEconomyTest.site(l,target);
  }
  void seed(Mob member){var old=new BlockState();old.type=new Object();l.testStates.put(support,old);l.testBlockEntities.remove(support);check(SeedFleshEconomy.seed(l,member,support,old),"seed");}
  FleshTransitionBlockEntity flesh(){return (FleshTransitionBlockEntity)l.getBlockEntity(support);}
  void cloneFlesh(){var f=new FleshTransitionBlockEntity();f.loadForTest(flesh().saveForTest());l.testBlockEntities.put(support,f);}
  HeartOrganEconomy.Ticket begin(){return HeartOrganEconomy.begin(l,heart,target,kind);}
  boolean start(HeartOrganEconomy.Ticket t){return HeartOrganEconomy.start(l,heart,target,t);}
  void place(){switch(kind){
   case EYE -> {l.testStates.put(target,ModBlocks.HIVE_EYE.get().defaultBlockState());l.testBlockEntities.put(target,new HeartOrganEconomyTest.Eye());}
   case POOL -> {l.testStates.put(target,ModBlocks.STOMACH_POOL.get().defaultBlockState());l.testBlockEntities.put(target,new StomachPoolBlockEntity());}
   case PILLAR -> {l.testStates.put(target,ModBlocks.NERVE_PILLAR.get().defaultBlockState());l.testBlockEntities.put(target,new NervePillarBlockEntity());}
  }}
 }
 static HiveSpendJournal.Action old(HeartOrganEconomy.Kind k){return switch(k){case EYE->HiveSpendJournal.Action.HEART_EYE;case POOL->HiveSpendJournal.Action.HEART_POOL;case PILLAR->HiveSpendJournal.Action.HEART_PILLAR;};}
 static HiveSpendJournal.Action modern(HeartOrganEconomy.Kind k){return switch(k){case EYE->HiveSpendJournal.Action.HEART_EYE_SUPPORTED;case POOL->HiveSpendJournal.Action.HEART_POOL_SUPPORTED;case PILLAR->HiveSpendJournal.Action.HEART_PILLAR_SUPPORTED;};}
 public static void main(String[] args)throws Exception{
  var root=Files.createTempDirectory("heart-organ-support-");
  try{var server=new MinecraftServer(root);
   for(var kind:HeartOrganEconomy.Kind.values()){
    var e=new Env(server,"main-"+kind,kind);e.seed(e.other);check(e.foreign.equals(SeedFleshEconomy.owner(e.l,e.support)) && e.begin()==null,"foreign support denied");
    e.seed(e.own);check(e.hive.equals(SeedFleshEconomy.owner(e.l,e.support)),"same-hive paid support");
    var t=e.begin();check(t!=null,"hold");var disk=HiveEconomyData.openExisting(root.resolve("main-"+kind+"/data/carnis_hive_economy_v6.dat"));
    var plan=disk.spend(t.tx()).plan();check(plan.action()==modern(kind) && disk.claimsSpendPosition(e.target.asLong()) && disk.claimsSpendPosition(e.support.asLong()),"target and support claimed on disk");
    check(HiveSpendJournal.positions(plan).length==2 && plan.sourcePosition()==null,"new geometry without persisted source NBT");
    var rival=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),e.foreign,HiveSpendJournal.Action.INFECT_BLOCK,e.support.asLong(),UUID.randomUUID());
    check(e.data.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT && disk.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT,"support conflict live and reload");
    check(!HeartOrganEconomy.bindPlaced(e.l,e.heart,e.target,t) && e.start(t) && !e.start(t),"start exactly once");
    e.place();check(HeartOrganEconomy.bindPlaced(e.l,e.heart,e.target,t)&&HeartOrganEconomy.settle(e.l,e.target,t,true,false),"commit with own support");
    check(e.data.held(e.hive)==0 && e.data.spend(t.tx()).state()==HiveSpendJournal.State.COMMITTED,"settled");
    try{HiveSpendJournal.Plan.initialPrice(UUID.randomUUID(),e.hive,modern(kind));throw new AssertionError("missing target accepted");}catch(IllegalArgumentException expected){}

    var legacy=new Env(server,"old-"+kind,kind);var oldTarget=new BlockPos(40,70,40);
    var oldPlan=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),legacy.hive,old(kind),oldTarget.asLong(),UUID.randomUUID());
    check(legacy.data.prepareSpendDurably(oldPlan)==HiveSpendJournal.Result.APPLIED,"prepare older staging record");
    disk=HiveEconomyData.openExisting(root.resolve("old-"+kind+"/data/carnis_hive_economy_v6.dat"));
    check(disk.claimsSpendPosition(oldTarget.asLong())&&!disk.claimsSpendPosition(oldTarget.below().asLong()) && legacy.begin()==null,"old footprint unchanged and old pending blocks new action");
    check(legacy.data.settleSpend(oldPlan.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release old fixture");
    t=legacy.begin();check(t!=null && legacy.start(t),"unbound legacy support allowed");
    check(!HeartOrganEconomy.settle(legacy.l,legacy.target,t,false,true,true) && legacy.data.held(legacy.hive)==modern(kind).price(),"cannot refund after start even if noPlacement flag forged");

    var bad=new Env(server,"bad-"+kind,kind);var partial=new CompoundTag();partial.putUUID("carnis:economy_hive",bad.hive);bad.flesh().loadForTest(partial);
    check(bad.begin()==null,"corrupt support denied");HeartOrganEconomyTest.site(bad.l,bad.target);
    check(bad.flesh().bindEconomicIdentity(bad.hive,UUID.randomUUID()) && bad.begin()==null,"unproven support denied");
    HeartOrganEconomyTest.site(bad.l,bad.target);bad.l.testUnloaded.add(bad.support);check(bad.begin()==null,"unloaded support denied");bad.l.testUnloaded.clear();
    var before=new Env(server,"before-"+kind,kind);t=before.begin();check(t!=null,"before hold");before.cloneFlesh();
    check(!before.start(t) && HeartOrganEconomy.settle(before.l,before.target,t,false,true,true) && before.data.held(before.hive)==0,"pre-start swap refunded");
    var during=new Env(server,"during-"+kind,kind);t=during.begin();check(t!=null&&during.start(t),"during start");during.place();during.cloneFlesh();
    check(!HeartOrganEconomy.bindPlaced(during.l,during.heart,during.target,t) && !HeartOrganEconomy.settle(during.l,during.target,t,false,true,true)
        && during.data.held(during.hive)==modern(kind).price(),"post-placement swap holds");
    disk=HiveEconomyData.openExisting(root.resolve("during-"+kind+"/data/carnis_hive_economy_v6.dat"));check(disk.claimsSpendPosition(during.support.asLong()),"uncertain claim durable");
    var end=new Env(server,"end-"+kind,kind);t=end.begin();check(t!=null && end.start(t),"end start");end.place();check(HeartOrganEconomy.bindPlaced(end.l,end.heart,end.target,t),"bind");end.cloneFlesh();
    check(!HeartOrganEconomy.settle(end.l,end.target,t,true,false) && end.data.held(end.hive)==modern(kind).price(),"support swap before settlement retains hold");
    var swapped=new Env(server,"heart-swap-"+kind,kind);t=swapped.begin();check(t!=null,"heart swap hold");
    var cloneHeart=new PulsingHeartBlockEntity(swapped.hp);cloneHeart.hive=swapped.heart.hive;cloneHeart.instance=swapped.heart.instance;swapped.l.testBlockEntities.put(swapped.hp,cloneHeart);
    check(!swapped.start(t) && HeartOrganEconomy.settle(swapped.l,swapped.target,t,false,true,true),"different physical heart rejected before placement");
   }
   System.out.println("HeartOrganSupportTest: PASS (actual accounting and receipts; stubbed world and callbacks)");
  }finally{NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}});}}
 }
}
