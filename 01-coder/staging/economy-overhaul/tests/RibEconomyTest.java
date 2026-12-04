import com.carnis.mod.block.entity.*;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;
public final class RibEconomyTest {
    static void check(boolean v,String m) { if (!v) throw new AssertionError(m); }
    static void site(ServerLevel l,BlockPos p) {
        for (var axis:RibEconomy.Axis.values()) for (int i=-2;i<=2;i++) {
            var support=RibEconomy.cell(p,axis,i).offset(0,-1,0); var solid=new BlockState(); solid.solid=true; l.testStates.put(support,solid);
        }
        var support=p.offset(0,-1,0); l.testStates.put(support,ModBlocks.LIVING_FLESH.get().defaultBlockState());
        l.testBlockEntities.put(support,new FleshTransitionBlockEntity());
        l.testStates.put(p,ModBlocks.SINEW_SPIKES.get().defaultBlockState());
    }
    static HiveStructureBlockEntity part(ServerLevel l,BlockPos p,RibEconomy.Axis axis,int i) {
        var cell=RibEconomy.cell(p,axis,i); l.testStates.put(cell,ModBlocks.RIB_BARRICADE.get().defaultBlockState());
        var be=new HiveStructureBlockEntity(); l.testBlockEntities.put(cell,be); return be;
    }
    static HiveStructureBlockEntity placeOne(ServerLevel l,BlockPos p,RibEconomy.Axis axis,Mob builder,RibEconomy.Ticket ticket,int i) {
        check(RibEconomy.canPlacePart(l,p,builder,ticket,i),"segment precheck");
        var be=part(l,p,axis,i); check(RibEconomy.acceptPart(l,p,builder,ticket,i),"segment accepted"); return be;
    }
    static void placePaid(ServerLevel l,BlockPos p,RibEconomy.Axis axis,Mob builder,RibEconomy.Ticket ticket) {
        for(int i=-2;i<=2;i++)placeOne(l,p,axis,builder,ticket,i);
    }
    public static void main(String[] args) throws Exception {
        var root=Files.createTempDirectory("rib-economy-");
        try {
            var level=new ServerLevel(new MinecraftServer(root),"overworld"); Mob builder=new Mob(), other=new Mob(), unbound=new Mob();
            UUID seed=UUID.randomUUID(), seed2=UUID.randomUUID();
            check(HiveFocusGame.infect(level,seed,builder,new BlockPos(0,64,0)),"first hive");
            check(HiveFocusGame.infect(level,seed2,other,new BlockPos(100,64,0)),"second hive");
            var data=HiveEconomyStore.attachExisting(level); UUID hive=data.starter(seed).plan().hive(), otherHive=data.starter(seed2).plan().hive();
            check(data.credit(hive,300),"fund"); var pos=new BlockPos(-180,-20,-35); site(level,pos);
            check(RibEconomy.chooseAxis(level,pos,unbound)==null,"unbound denied");
            var centerSupport=pos.offset(0,-1,0); var flesh=level.testBlockEntities.remove(centerSupport);
            check(RibEconomy.chooseAxis(level,pos,builder)==null,"missing center support BE"); level.testBlockEntities.put(centerSupport,flesh);
            var sx=RibEconomy.cell(pos,RibEconomy.Axis.X,2).offset(0,-1,0); level.testUnloaded.add(sx);
            check(!RibEconomy.mayBuild(level,pos,builder,RibEconomy.Axis.X) && RibEconomy.chooseAxis(level,pos,builder)==RibEconomy.Axis.Z,"unloaded X support selects Z"); level.testUnloaded.clear();
            level.testBorder.allowed=false; check(RibEconomy.chooseAxis(level,pos,builder)==null,"world border enforced"); level.testBorder.allowed=true;
            var unknown=RibEconomy.cell(pos,RibEconomy.Axis.X,1).below();var unknownBefore=level.getBlockState(unknown);
            var unknownState=ModBlocks.NEURAL_MOSS.get().defaultBlockState();unknownState.solid=true;level.testStates.put(unknown,unknownState);
            check(!RibEconomy.mayBuild(level,pos,builder,RibEconomy.Axis.X),"unknown support declaring missing BE denied");level.testStates.put(unknown,unknownBefore);
            level.testBlockEntities.put(unknown,new Object());
            check(!RibEconomy.mayBuild(level,pos,builder,RibEconomy.Axis.X),"unknown support BE denied");level.testBlockEntities.remove(unknown);
            var xside=RibEconomy.cell(pos,RibEconomy.Axis.X,2); level.testStates.put(xside,ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(RibEconomy.chooseAxis(level,pos,builder)==RibEconomy.Axis.Z,"blocked X chooses Z");
            var zside=RibEconomy.cell(pos,RibEconomy.Axis.Z,-2); level.testBlockEntities.put(zside,new Object());
            check(RibEconomy.chooseAxis(level,pos,builder)==null,"foreign BE blocks Z"); level.testBlockEntities.remove(zside);
            var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.INFECT_BLOCK,zside.offset(0,-1,0).asLong(),UUID.randomUUID());
            check(data.beginSpend(claim)==HiveSpendJournal.Result.APPLIED && RibEconomy.chooseAxis(level,pos,builder)==null,"claimed support blocks Z");
            check(data.settleSpend(claim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release support claim");
            check(RibEconomy.chooseAxis(level,pos,builder)==RibEconomy.Axis.Z,"fallback Z eligible");
            var first=RibEconomy.begin(level,pos,builder,RibEconomy.Axis.Z); check(first!=null && data.held(hive)==100 && data.available(hive)==350,"hold 100");
            var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat")); var plan=disk.spend(first.tx()).plan();
            check(plan.action()==HiveSpendJournal.Action.BUILD_RIB_Z && plan.cost()==100 && plan.targetPosition()==pos.asLong() && plan.targetInstance()!=null,"durable axis and identity");
            var cells=HiveSpendJournal.positions(plan); check(cells.length==10,"five line cells and five supports");
            for (int i=-2;i<=2;i++) for (int dy=-1;dy<=0;dy++) {
                long cell=RibEconomy.cell(pos,RibEconomy.Axis.Z,i).offset(0,dy,0).asLong();
                check(java.util.Arrays.stream(cells).anyMatch(c->c==cell),"negative Z footprint");
                var rival=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.INFECT_BLOCK,cell,UUID.randomUUID());
                check(data.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT && disk.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT,"claim survives reload");
            }
            var xp=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.BUILD_RIB_X,pos.asLong(),UUID.randomUUID());
            check(data.beginSpend(xp)==HiveSpendJournal.Result.CONFLICT,"perpendicular lines cannot overlap");
            var discount=new HiveSpendJournal.Plan(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.BUILD_RIB_X,99,new BlockPos(200,64,0).asLong(),UUID.randomUUID());
            check(data.beginSpend(discount)==HiveSpendJournal.Result.CONFLICT,"no discount");
            for (var action:new HiveSpendJournal.Action[]{HiveSpendJournal.Action.BUILD_RIB_X,HiveSpendJournal.Action.BUILD_RIB_Z}) {
                try { HiveSpendJournal.Plan.initialPrice(UUID.randomUUID(),hive,action); throw new AssertionError("missing target"); }
                catch (IllegalArgumentException expected) { }
            }
            check(!RibEconomy.start(level,pos,other,first) && !RibEconomy.start(new ServerLevel(level.getServer(),"other"),pos,builder,first),"builder and world identity");
            level.testUnloaded.add(zside); check(!RibEconomy.start(level,pos,builder,first),"preflight rechecked"); level.testUnloaded.clear();
            check(RibEconomy.cancelBeforeStart(level,pos,first) && !RibEconomy.cancelBeforeStart(level,pos,first) && data.held(hive)==0,"refund before start");
            var t=RibEconomy.begin(level,pos,builder,RibEconomy.Axis.Z); check(t!=null && RibEconomy.start(level,pos,builder,t),"start Z");
            check(!RibEconomy.cancelBeforeStart(level,pos,t) && !RibEconomy.start(level,pos,builder,t),"post-start hold");
            check(!RibEconomy.canPlacePart(level,pos,builder,t,-3) && !RibEconomy.canPlacePart(level,pos,other,t,1),"part and builder boundaries");
            UUID intruder=UUID.randomUUID(); var zmid=RibEconomy.cell(pos,RibEconomy.Axis.Z,1);
            check(data.bindBlock(zmid.asLong(),intruder,otherHive,HiveOwnership.BlockKind.ORGAN),"callback indexed target");
            check(!RibEconomy.canPlacePart(level,pos,builder,t,-2),"future indexed object stops construction"); check(data.removeBlock(zmid.asLong(),intruder),"clear fixture");
            var firstPlaced=placeOne(level,pos,RibEconomy.Axis.Z,builder,t,-2);
            var firstCell=RibEconomy.cell(pos,RibEconomy.Axis.Z,-2);
            level.testStates.put(firstCell,ModBlocks.RIB_BARRICADE.get().defaultBlockState());
            check(RibEconomy.canPlacePart(level,pos,builder,t,-1),"legitimate fence state update allowed");
            level.testBlockEntities.put(firstCell,new HiveStructureBlockEntity());
            check(!RibEconomy.canPlacePart(level,pos,builder,t,-1),"already placed BE replacement detected");level.testBlockEntities.put(firstCell,firstPlaced);
            for (int i=-1;i<2;i++) placeOne(level,pos,RibEconomy.Axis.Z,builder,t,i);
            check(!RibEconomy.bindBuilt(level,pos,builder,t) && !RibEconomy.finish(level,pos,builder,t),"missing end cannot commit");
            var end=placeOne(level,pos,RibEconomy.Axis.Z,builder,t,2); var base=(HiveStructureBlockEntity)level.getBlockEntity(pos);
            var segment=RibEconomy.cell(pos,RibEconomy.Axis.Z,-1); var oldSegment=level.testBlockEntities.remove(segment);
            check(!RibEconomy.bindBuilt(level,pos,builder,t),"missing segment BE"); level.testBlockEntities.put(segment,oldSegment);
            check(!RibEconomy.bindBuilt(level,pos,other,t) && RibEconomy.bindBuilt(level,pos,builder,t),"same builder binds all");
            UUID instance=data.spend(t.tx()).plan().targetInstance();
            for (int i=-2;i<=2;i++) { var be=(HiveStructureBlockEntity)level.getBlockEntity(RibEconomy.cell(pos,RibEconomy.Axis.Z,i));
                check(instance.equals(be.economicInstanceId()) && hive.equals(be.economicHiveId()),"every segment identity"); }
            check(RibEconomy.bindBuilt(level,pos,builder,t),"binding repeat is idempotent");
            UUID conflicting=UUID.randomUUID(); check(data.bindBlock(zmid.asLong(),conflicting,otherHive,HiveOwnership.BlockKind.ORGAN),"late index conflict");
            check(!RibEconomy.finish(level,pos,builder,t) && data.held(hive)==100,"late indexed replacement prevents settlement");
            check(data.removeBlock(zmid.asLong(),conflicting),"clear late conflict");
            var endPos=RibEconomy.cell(pos,RibEconomy.Axis.Z,2); var clone=new HiveStructureBlockEntity();clone.loadForTest(end.saveForTest());level.testBlockEntities.put(endPos,clone);
            check(!RibEconomy.finish(level,pos,builder,t),"same-ID physical replacement cannot commit"); level.testBlockEntities.put(endPos,end);
            check(RibEconomy.finish(level,pos,builder,t) && !RibEconomy.finish(level,pos,builder,t) && data.available(hive)==350 && data.held(hive)==0,"commit once");
            disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(t.tx()).state()==HiveSpendJournal.State.COMMITTED && disk.block(pos.asLong()).instance().equals(instance),"commit persisted");
            check(RibEconomy.binding(level,pos)!=null,"axis resolved from Z journal");
            level.testUnloaded.add(endPos); check(RibEconomy.binding(level,pos)==null,"unloaded not verified"); level.testUnloaded.clear();
            level.testBlockEntities.put(endPos,new HiveStructureBlockEntity()); check(RibEconomy.binding(level,pos)==null,"replacement cannot inherit"); level.testBlockEntities.put(endPos,end);
            RibEconomy.removed(level,endPos); check(data.block(pos.asLong())!=null,"noncenter removal doesn't remove index");
            level.testBlockEntities.put(pos,new HiveStructureBlockEntity()); RibEconomy.removed(level,pos); check(data.block(pos.asLong())!=null,"unbound center removal ignored");
            level.testBlockEntities.put(pos,base); RibEconomy.removed(level,pos); check(data.block(pos.asLong())==null,"matching center removed");
            var pendingPos=new BlockPos(20,64,0); site(level,pendingPos); var pending=RibEconomy.begin(level,pendingPos,builder,RibEconomy.Axis.X);
            check(pending!=null && RibEconomy.start(level,pendingPos,builder,pending),"begin X");
            var xplan=data.spend(pending.tx()).plan(); check(xplan.action()==HiveSpendJournal.Action.BUILD_RIB_X,"X plan");
            for (int i=-2;i<=2;i++) for (int dy=-1;dy<=0;dy++) {
                long c=RibEconomy.cell(pendingPos,RibEconomy.Axis.X,i).offset(0,dy,0).asLong();
                check(java.util.Arrays.stream(HiveSpendJournal.positions(xplan)).anyMatch(v->v==c),"X footprint");
            }
            var pendingCell=RibEconomy.cell(pendingPos,RibEconomy.Axis.X,-2);var future=RibEconomy.cell(pendingPos,RibEconomy.Axis.X,2);
            check(RibEconomy.canPlacePart(level,pendingPos,builder,pending,-2),"pending first precheck");
            level.testSetHook=()->level.testStates.put(future,ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(level.setBlockAndUpdate(pendingCell,ModBlocks.RIB_BARRICADE.get().defaultBlockState()),"first segment with callback");level.testSetHook=null;
            check(!RibEconomy.acceptPart(level,pendingPos,builder,pending,-2) && level.getBlockState(future).is(ModBlocks.NERVE_PILLAR.get()),"callback replacement not overwritten");
            check(!RibEconomy.cancelBeforeStart(level,pendingPos,pending) && data.held(hive)==100,"partial stays held");
            var another=new BlockPos(30,64,0); site(level,another); check(RibEconomy.chooseAxis(level,another,builder)==null,"pending X blocks both axes");
            var otherPos=new BlockPos(130,64,0); site(level,otherPos); check(RibEconomy.chooseAxis(level,otherPos,other)!=null,"other hive unaffected");
            disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat")); check(disk.spend(pending.tx()).state()==HiveSpendJournal.State.HELD,"pending persisted");
            UUID drain=UUID.randomUUID(); check(data.tryReserve(otherHive,drain,51,TreasuryLedger.Priority.GROWTH) && data.commit(drain),"reduce funds");
            check(RibEconomy.chooseAxis(level,otherPos,other)==null,"insufficient funds"); check(data.credit(otherHive,51),"restore funds");
            byte[] before=Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat")); NbtIo.failWrites=true;
            try { check(RibEconomy.begin(level,otherPos,other,RibEconomy.Axis.X)==null,"failed prepare"); } finally { NbtIo.failWrites=false; }
            check(data.isWriteFailed() && java.util.Arrays.equals(before,Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat")))
                    && level.getBlockState(otherPos).is(ModBlocks.SINEW_SPIKES.get()),"quarantined before mutation");
            var root3=root.resolve("partial-bind"); Files.createDirectories(root3); var l3=new ServerLevel(new MinecraftServer(root3),"overworld");
            var b3=new Mob(); UUID seed4=UUID.randomUUID(); check(HiveFocusGame.infect(l3,seed4,b3,new BlockPos(0,64,0)),"partial fixture");
            var d3=HiveEconomyStore.attachExisting(l3); UUID h3=d3.starter(seed4).plan().hive(); var p3=new BlockPos(7,64,0); site(l3,p3);
            var t3=RibEconomy.begin(l3,p3,b3,RibEconomy.Axis.X); check(t3!=null && RibEconomy.start(l3,p3,b3,t3),"partial start");
            placePaid(l3,p3,RibEconomy.Axis.X,b3,t3);
            ((HiveStructureBlockEntity)l3.getBlockEntity(RibEconomy.cell(p3,RibEconomy.Axis.X,-1))).failBind=true;
            check(!RibEconomy.bindBuilt(l3,p3,b3,t3) && !RibEconomy.finish(l3,p3,b3,t3) && !RibEconomy.cancelBeforeStart(l3,p3,t3)
                    && d3.held(h3)==100 && d3.block(p3.asLong())!=null,"partial binding holds and retains index");
            var disk3=HiveEconomyData.openExisting(root3.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk3.spend(t3.tx()).state()==HiveSpendJournal.State.HELD && disk3.held(h3)==100,"partial binding durable pending");
            var root2=root.resolve("settle"); Files.createDirectories(root2); var l2=new ServerLevel(new MinecraftServer(root2),"overworld");
            var b2=new Mob(); UUID seed3=UUID.randomUUID(); check(HiveFocusGame.infect(l2,seed3,b2,new BlockPos(0,64,0)),"settlement fixture");
            var d2=HiveEconomyStore.attachExisting(l2); UUID h2=d2.starter(seed3).plan().hive(); var p2=new BlockPos(5,64,0); site(l2,p2);
            var t2=RibEconomy.begin(l2,p2,b2,RibEconomy.Axis.X); check(t2!=null && RibEconomy.start(l2,p2,b2,t2),"settlement start");
            placePaid(l2,p2,RibEconomy.Axis.X,b2,t2); check(RibEconomy.bindBuilt(l2,p2,b2,t2),"settlement bind"); NbtIo.failWrites=true;
            try { RibEconomy.finish(l2,p2,b2,t2); throw new AssertionError("settle failure hidden"); }
            catch (IllegalStateException expected) { } finally { NbtIo.failWrites=false; }
            var disk2=HiveEconomyData.openExisting(root2.resolve("data/carnis_hive_economy_v6.dat"));
            check(d2.isWriteFailed() && disk2.spend(t2.tx()).state()==HiveSpendJournal.State.HELD && disk2.held(h2)==100
                    && l2.getBlockState(p2).is(ModBlocks.RIB_BARRICADE.get()),"failed settle durable hold");
            System.out.println("RibEconomyTest: PASS (stubbed world and fake NBT; supplied callback outcomes)");
        } finally {
            NbtIo.failWrites=false;
            try (var paths=Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
