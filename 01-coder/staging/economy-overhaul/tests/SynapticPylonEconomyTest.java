import com.carnis.mod.block.SynapticPylonBlock;
import com.carnis.mod.block.entity.*;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.NbtIo;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import java.nio.file.Files;
import java.util.UUID;
public final class SynapticPylonEconomyTest {
    static void check(boolean v,String m) { if (!v) throw new AssertionError(m); }
    static void site(ServerLevel l, BlockPos p) {
        var support=p.offset(0,-1,0); l.testStates.put(support,ModBlocks.LIVING_FLESH.get().defaultBlockState());
        l.testBlockEntities.put(support,new FleshTransitionBlockEntity());
        l.testStates.put(p,ModBlocks.NEURAL_MOSS.get().defaultBlockState()); l.testBlockEntities.put(p,new NeuralMossBlockEntity());
    }
    static HiveStructureBlockEntity part(ServerLevel l,BlockPos p,int i) {
        var cell=p.offset(0,i,0);
        l.testStates.put(cell,ModBlocks.SYNAPTIC_PYLON.get().defaultBlockState().setValue(SynapticPylonBlock.PART,SynapticPylonBlock.Part.values()[i]));
        var be=new HiveStructureBlockEntity(); l.testBlockEntities.put(cell,be); return be;
    }
    static void placePaid(ServerLevel l,BlockPos p,Mob builder,SynapticPylonEconomy.Ticket ticket) {
        for (int i=0;i<4;i++) {
            check(SynapticPylonEconomy.canPlacePart(l,p,builder,ticket,i),"part precheck");
            part(l,p,i); check(SynapticPylonEconomy.acceptPart(l,p,builder,ticket,i),"part accepted");
        }
    }
    public static void main(String[] args) throws Exception {
        var root=Files.createTempDirectory("synaptic-economy-");
        try {
            var level=new ServerLevel(new MinecraftServer(root),"overworld"); Mob builder=new Mob(), other=new Mob(), unbound=new Mob();
            UUID seed=UUID.randomUUID(), seed2=UUID.randomUUID();
            check(HiveFocusGame.infect(level,seed,builder,new BlockPos(0,64,0)),"hive");
            check(HiveFocusGame.infect(level,seed2,other,new BlockPos(100,64,0)),"other hive");
            var data=HiveEconomyStore.attachExisting(level); UUID hive=data.starter(seed).plan().hive(), otherHive=data.starter(seed2).plan().hive();
            check(data.credit(hive,300),"fund"); var pos=new BlockPos(-180,-20,-35); var support=pos.offset(0,-1,0); var top=pos.offset(0,3,0); site(level,pos);
            check(!SynapticPylonEconomy.mayBuild(level,pos,unbound),"unbound rejected");
            var moss=level.testBlockEntities.remove(pos); check(!SynapticPylonEconomy.mayBuild(level,pos,builder),"moss BE required"); level.testBlockEntities.put(pos,moss);
            var flesh=level.testBlockEntities.remove(support); check(!SynapticPylonEconomy.mayBuild(level,pos,builder),"support BE required"); level.testBlockEntities.put(support,flesh);
            level.testUnloaded.add(top); check(!SynapticPylonEconomy.mayBuild(level,pos,builder),"unloaded crown"); level.testUnloaded.clear();
            level.testBorder.allowed=false;check(!SynapticPylonEconomy.mayBuild(level,pos,builder),"world border excludes site");level.testBorder.allowed=true;
            level.testStates.put(top,ModBlocks.NERVE_PILLAR.get().defaultBlockState()); check(!SynapticPylonEconomy.mayBuild(level,pos,builder),"blocked crown"); level.testStates.remove(top);
            level.testBlockEntities.put(top,new Object()); check(!SynapticPylonEconomy.mayBuild(level,pos,builder),"foreign BE denied"); level.testBlockEntities.remove(top);
            var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.INFECT_BLOCK,top.asLong(),UUID.randomUUID());
            check(data.beginSpend(claim)==HiveSpendJournal.Result.APPLIED && !SynapticPylonEconomy.mayBuild(level,pos,builder),"claimed crown skipped");
            check(data.settleSpend(claim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release claim");
            var first=SynapticPylonEconomy.begin(level,pos,builder); check(first!=null && data.held(hive)==100 && data.available(hive)==350,"hold 100");
            var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat")); var plan=disk.spend(first.tx()).plan();
            check(plan.action()==HiveSpendJournal.Action.BUILD_SYNAPTIC_PYLON && plan.targetPosition()==pos.asLong() && plan.cost()==100 && plan.targetInstance()!=null,"persist plan");
            var cells=HiveSpendJournal.positions(plan); check(cells.length==5,"five cells");
            for (int dy=-1;dy<=3;dy++) {
                long cell=pos.offset(0,dy,0).asLong(); check(cells[dy+1]==cell,"negative footprint");
                var rival=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.INFECT_BLOCK,cell,UUID.randomUUID());
                check(data.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT && disk.beginSpend(rival)==HiveSpendJournal.Result.CONFLICT,"claim survives reload");
            }
            var discount=new HiveSpendJournal.Plan(UUID.randomUUID(),otherHive,HiveSpendJournal.Action.BUILD_SYNAPTIC_PYLON,99,new BlockPos(200,64,0).asLong(),UUID.randomUUID());
            check(data.beginSpend(discount)==HiveSpendJournal.Result.CONFLICT,"no discount");
            try { HiveSpendJournal.Plan.initialPrice(UUID.randomUUID(),hive,HiveSpendJournal.Action.BUILD_SYNAPTIC_PYLON); throw new AssertionError("missing target"); }
            catch (IllegalArgumentException expected) { }
            check(!SynapticPylonEconomy.start(level,pos,other,first) && !SynapticPylonEconomy.start(new ServerLevel(level.getServer(),"other"),pos,builder,first),"builder and world identity");
            level.testUnloaded.add(top); check(!SynapticPylonEconomy.start(level,pos,builder,first),"preflight rechecked"); level.testUnloaded.clear();
            level.testBlockEntities.put(pos,new NeuralMossBlockEntity());
            check(!SynapticPylonEconomy.start(level,pos,builder,first),"same-state moss entity replacement rejected"); level.testBlockEntities.put(pos,moss);
            check(SynapticPylonEconomy.cancelBeforeStart(level,pos,first) && !SynapticPylonEconomy.cancelBeforeStart(level,pos,first) && data.held(hive)==0,"refund before start once");
            var t=SynapticPylonEconomy.begin(level,pos,builder); check(t!=null && SynapticPylonEconomy.start(level,pos,builder,t),"start");
            check(!SynapticPylonEconomy.cancelBeforeStart(level,pos,t) && !SynapticPylonEconomy.start(level,pos,builder,t),"no post-start refund");
            check(!SynapticPylonEconomy.canPlacePart(level,pos,builder,t,-1) && !SynapticPylonEconomy.canPlacePart(level,pos,builder,t,4)
                    && !SynapticPylonEconomy.canPlacePart(level,pos,other,t,1),"part and builder boundaries");
            UUID intruder=UUID.randomUUID(); var middle=pos.offset(0,2,0);
            check(data.bindBlock(middle.asLong(),intruder,otherHive,HiveOwnership.BlockKind.ORGAN),"callback indexed future part");
            check(!SynapticPylonEconomy.canPlacePart(level,pos,builder,t,0),"future indexed organ blocks first step"); check(data.removeBlock(middle.asLong(),intruder),"remove fixture");
            check(SynapticPylonEconomy.canPlacePart(level,pos,builder,t,0),"base precheck");
            var base=part(level,pos,0);check(SynapticPylonEconomy.acceptPart(level,pos,builder,t,0),"base accepted");
            check(SynapticPylonEconomy.canPlacePart(level,pos,builder,t,1),"lower precheck");
            var lower=part(level,pos,1);check(SynapticPylonEconomy.acceptPart(level,pos,builder,t,1),"lower accepted");
            level.testBlockEntities.put(pos.offset(0,1,0),new HiveStructureBlockEntity());
            check(!SynapticPylonEconomy.canPlacePart(level,pos,builder,t,2),"replaced prior segment stops build");level.testBlockEntities.put(pos.offset(0,1,0),lower);
            check(SynapticPylonEconomy.canPlacePart(level,pos,builder,t,2),"upper precheck");
            var middleEntity=part(level,pos,2);check(SynapticPylonEconomy.acceptPart(level,pos,builder,t,2),"upper accepted");
            check(!SynapticPylonEconomy.bindBuilt(level,pos,builder,t) && !SynapticPylonEconomy.finish(level,pos,builder,t),"missing crown cannot commit");
            check(SynapticPylonEconomy.canPlacePart(level,pos,builder,t,3),"crown precheck");
            var crown=part(level,pos,3); check(SynapticPylonEconomy.acceptPart(level,pos,builder,t,3),"crown accepted");
            level.testStates.get(top).setValue(SynapticPylonBlock.PART,SynapticPylonBlock.Part.UPPER);
            check(!SynapticPylonEconomy.bindBuilt(level,pos,builder,t),"wrong part order"); level.testStates.get(top).setValue(SynapticPylonBlock.PART,SynapticPylonBlock.Part.CROWN);
            level.testBlockEntities.remove(middle); check(!SynapticPylonEconomy.bindBuilt(level,pos,builder,t),"missing part BE"); level.testBlockEntities.put(middle,middleEntity);
            check(!PylonWorldFence.auraAllowed(level,pos),"unbound completed held structure cannot project aura");
            check(!SynapticPylonEconomy.bindBuilt(level,pos,other,t) && SynapticPylonEconomy.bindBuilt(level,pos,builder,t),"same builder binds all");
            check(!PylonWorldFence.auraAllowed(level,pos),"bound structure still paused until commit");
            UUID instance=data.spend(t.tx()).plan().targetInstance();
            for (int dy=0;dy<4;dy++) { var be=(HiveStructureBlockEntity)level.getBlockEntity(pos.offset(0,dy,0));
                check(instance.equals(be.economicInstanceId()) && hive.equals(be.economicHiveId()),"every segment bound"); }
            check(SynapticPylonEconomy.bindBuilt(level,pos,builder,t),"same binding idempotent");
            var clone=new HiveStructureBlockEntity(); clone.loadForTest(crown.saveForTest());
            level.testBlockEntities.put(top,clone); check(!SynapticPylonEconomy.finish(level,pos,builder,t),"same-ID different entity prevents settlement"); level.testBlockEntities.put(top,crown);
            check(SynapticPylonEconomy.finish(level,pos,builder,t) && !SynapticPylonEconomy.finish(level,pos,builder,t) && data.available(hive)==350 && data.held(hive)==0,"charge once");
            disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(t.tx()).state()==HiveSpendJournal.State.COMMITTED && disk.block(pos.asLong()).instance().equals(instance),"commit persisted");
            check(SynapticPylonEconomy.binding(level,pos)!=null && PylonWorldFence.auraAllowed(level,pos),"complete committed pylon verified and active");
            SynapticPylonEconomy.removed(level,top); check(data.block(pos.asLong())!=null, "non-indexed segment cannot remove base entry");
            level.testUnloaded.add(top);
            check(SynapticPylonEconomy.binding(level,pos)==null,"unloaded uncertain"); level.testUnloaded.clear();
            level.testBlockEntities.put(top,new HiveStructureBlockEntity()); check(SynapticPylonEconomy.binding(level,pos)==null,"same-state unbound replacement rejected"); level.testBlockEntities.put(top,crown);
            var replacement=new HiveStructureBlockEntity(); level.testBlockEntities.put(pos,replacement); SynapticPylonEconomy.removed(level,pos);
            check(data.block(pos.asLong())!=null,"replacement removal does not unregister"); level.testBlockEntities.put(pos,base);
            level.testStates.get(pos).setValue(SynapticPylonBlock.PART,SynapticPylonBlock.Part.LOWER);
            SynapticPylonEconomy.removed(level,pos); check(data.block(pos.asLong())==null,"matching coordinate unregisters even after part property changed");
            var pendingPos=new BlockPos(20,64,0); site(level,pendingPos); var pending=SynapticPylonEconomy.begin(level,pendingPos,builder);
            check(pending!=null && SynapticPylonEconomy.start(level,pendingPos,builder,pending),"start partial");
            check(SynapticPylonEconomy.canPlacePart(level,pendingPos,builder,pending,0),"base precheck");
            var pendingTop=pendingPos.above(3); level.testSetHook=()->level.testStates.put(pendingTop,ModBlocks.NERVE_PILLAR.get().defaultBlockState());
            check(level.setBlockAndUpdate(pendingPos,ModBlocks.SYNAPTIC_PYLON.get().defaultBlockState().setValue(SynapticPylonBlock.PART,SynapticPylonBlock.Part.BASE)),"base with callback");
            level.testSetHook=null;
            check(!SynapticPylonEconomy.acceptPart(level,pendingPos,builder,pending,0)
                    && !SynapticPylonEconomy.canPlacePart(level,pendingPos,builder,pending,1)
                    && level.getBlockState(pendingTop).is(ModBlocks.NERVE_PILLAR.get()),"callback replaced future cell; no overwrite");
            check(!SynapticPylonEconomy.cancelBeforeStart(level,pendingPos,pending) && data.held(hive)==100,"partial hold");
            var another=new BlockPos(30,64,0); site(level,another); check(!SynapticPylonEconomy.mayBuild(level,another,builder),"pending blocks hive");
            var otherSite=new BlockPos(130,64,0); site(level,otherSite); check(SynapticPylonEconomy.mayBuild(level,otherSite,other),"other hive unaffected");
            disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(pending.tx()).state()==HiveSpendJournal.State.HELD && disk.hasPendingSpend(hive,HiveSpendJournal.Action.BUILD_SYNAPTIC_PYLON),"pending durable");
            UUID drain=UUID.randomUUID(); check(data.tryReserve(otherHive,drain,51,TreasuryLedger.Priority.GROWTH) && data.commit(drain),"reduce funds");
            check(!SynapticPylonEconomy.mayBuild(level,otherSite,other),"insufficient funds"); check(data.credit(otherHive,51),"restore funds");
            byte[] before=Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat")); NbtIo.failWrites=true;
            try { check(SynapticPylonEconomy.begin(level,otherSite,other)==null,"failed prepare"); } finally { NbtIo.failWrites=false; }
            check(data.isWriteFailed() && java.util.Arrays.equals(before,Files.readAllBytes(root.resolve("data/carnis_hive_economy_v6.dat")))
                    && level.getBlockState(otherSite).is(ModBlocks.NEURAL_MOSS.get()),"quarantine before world mutation");
            var root3=root.resolve("partial-bind"); Files.createDirectories(root3); var l3=new ServerLevel(new MinecraftServer(root3),"overworld");
            var b3=new Mob(); UUID seed4=UUID.randomUUID(); check(HiveFocusGame.infect(l3,seed4,b3,new BlockPos(0,64,0)),"partial fixture hive");
            var d3=HiveEconomyStore.attachExisting(l3); UUID h3=d3.starter(seed4).plan().hive(); var p3=new BlockPos(7,64,0); site(l3,p3);
            var t3=SynapticPylonEconomy.begin(l3,p3,b3); check(t3!=null && SynapticPylonEconomy.start(l3,p3,b3,t3),"partial fixture start");
            placePaid(l3,p3,b3,t3);
            ((HiveStructureBlockEntity)l3.getBlockEntity(p3.offset(0,2,0))).failBind=true;
            check(!SynapticPylonEconomy.bindBuilt(l3,p3,b3,t3) && !SynapticPylonEconomy.finish(l3,p3,b3,t3)
                    && !SynapticPylonEconomy.cancelBeforeStart(l3,p3,t3) && d3.held(h3)==100 && d3.block(p3.asLong())!=null,
                    "partial identity binding retains index and hold");
            var originalBound=(HiveStructureBlockEntity)l3.getBlockEntity(p3);var boundClone=new HiveStructureBlockEntity();boundClone.loadForTest(originalBound.saveForTest());
            l3.testBlockEntities.put(p3,boundClone);check(!SynapticPylonEconomy.bindBuilt(l3,p3,b3,t3),"partial bind cannot adopt copied entity");l3.testBlockEntities.put(p3,originalBound);
            var disk3=HiveEconomyData.openExisting(root3.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk3.spend(t3.tx()).state()==HiveSpendJournal.State.HELD && disk3.held(h3)==100, "partial bind remains durable pending");
            var root2=root.resolve("settle"); Files.createDirectories(root2); var l2=new ServerLevel(new MinecraftServer(root2),"overworld");
            var b2=new Mob(); UUID seed3=UUID.randomUUID(); check(HiveFocusGame.infect(l2,seed3,b2,new BlockPos(0,64,0)),"fixture hive");
            var d2=HiveEconomyStore.attachExisting(l2); UUID h2=d2.starter(seed3).plan().hive(); var p2=new BlockPos(5,64,0); site(l2,p2);
            var t2=SynapticPylonEconomy.begin(l2,p2,b2); check(t2!=null && SynapticPylonEconomy.start(l2,p2,b2,t2),"fixture start");
            placePaid(l2,p2,b2,t2); check(SynapticPylonEconomy.bindBuilt(l2,p2,b2,t2),"fixture bind"); NbtIo.failWrites=true;
            try { SynapticPylonEconomy.finish(l2,p2,b2,t2); throw new AssertionError("settle failure hidden"); }
            catch (IllegalStateException expected) { } finally { NbtIo.failWrites=false; }
            var disk2=HiveEconomyData.openExisting(root2.resolve("data/carnis_hive_economy_v6.dat"));
            check(d2.isWriteFailed() && disk2.spend(t2.tx()).state()==HiveSpendJournal.State.HELD && disk2.held(h2)==100
                    && l2.getBlockState(p2).is(ModBlocks.SYNAPTIC_PYLON.get()),"settle failure durable hold");
            System.out.println("SynapticPylonEconomyTest: PASS (stubbed world and fake NBT; supplied callback outcomes)");
        } finally {
            NbtIo.failWrites=false;
            try (var paths=Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p -> {
                try { Files.deleteIfExists(p); } catch (Exception e) { throw new RuntimeException(e); }
            }); }
        }
    }
}
