import com.carnis.mod.economy.*;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import java.nio.file.Files;
import java.util.UUID;

public final class SeedFleshEconomyTest {
    static void check(boolean v,String m) { if(!v) throw new AssertionError(m); }
    static BlockState soil(ServerLevel l,BlockPos p) { var s=new BlockState(); s.type=new Object(); l.testStates.put(p,s); return s; }
    public static void main(String[] args) throws Exception {
        var root=Files.createTempDirectory("seed-flesh-");
        try {
            var emptyRoot=root.resolve("empty-dimension");
            var empty=new ServerLevel(new MinecraftServer(emptyRoot),"overworld");
            var emptyPos=new BlockPos(3,64,0); empty.testStates.put(emptyPos,ModBlocks.LIVING_FLESH.get().defaultBlockState());
            empty.testBlockEntities.put(emptyPos,new FleshTransitionBlockEntity());
            check(SeedFleshEconomy.legacyFleshAllowed(empty,emptyPos),"uninitialized world keeps legacy path");
            Files.createDirectories(emptyRoot.resolve("data"));
            Files.createFile(emptyRoot.resolve("data/carnis_hive_economy_v6.initialized"));
            check(!SeedFleshEconomy.legacyFleshAllowed(empty,emptyPos),"missing initialized ledger fails closed");
            var level=new ServerLevel(new MinecraftServer(root),"overworld");
            var host=new Mob(); var source=UUID.randomUUID(); var origin=new BlockPos(0,64,0);
            check(HiveFocusGame.infect(level,source,host,origin),"source bound");
            var data=HiveEconomyStore.attachExisting(level); var hive=data.starter(source).plan().hive();
            var p=new BlockPos(3,64,0); var old=soil(level,p); var stranger=new Mob();
            check(!SeedFleshEconomy.seed(level,stranger,p,old) && level.testSetCalls==0, "unbound source refused");
            var stale = new BlockState(); stale.type=new Object();
            check(!SeedFleshEconomy.seed(level,host,p,stale) && data.available(hive)==150,"stale target refused before hold");
            level.testUnloaded.add(p);
            check(!SeedFleshEconomy.seed(level,host,p,old) && data.available(hive)==150,"unloaded refuses"); level.testUnloaded.clear();
            level.testSetHook = () -> check(!SeedFleshEconomy.legacyFleshAllowed(level,p), "callback cannot run legacy growth before NBT binding");
            check(SeedFleshEconomy.seed(level,host,p,old), "paid seed"); level.testSetHook=null;
            check(data.available(hive)==145 && data.held(hive)==0 && hive.equals(SeedFleshEconomy.owner(level,p)), "committed identity and price");
            check(!SeedFleshEconomy.legacyFleshAllowed(level,p), "bound tissue cannot use legacy growth or feed");
            var flesh=(FleshTransitionBlockEntity)level.getBlockEntity(p); UUID tx=flesh.economicInstanceId();
            var saved=flesh.saveForTest(); var restored=new FleshTransitionBlockEntity(); restored.loadForTest(saved); level.testBlockEntities.put(p,restored);
            check(hive.equals(SeedFleshEconomy.owner(level,p)),"fake NBT round trip");
            var copy=new BlockPos(4,64,0); level.testStates.put(copy,ModBlocks.LIVING_FLESH.get().defaultBlockState());
            var copied=new FleshTransitionBlockEntity(); copied.loadForTest(saved); level.testBlockEntities.put(copy,copied);
            check(SeedFleshEconomy.owner(level,copy)==null,"NBT copy to other coordinate is not ownership");
            level.testBlockEntities.put(p,new FleshTransitionBlockEntity());
            check(SeedFleshEconomy.owner(level,p)==null && SeedFleshEconomy.legacyFleshAllowed(level,p),"unbound replacement has no proof"); level.testBlockEntities.put(p,restored);
            var corrupted=new FleshTransitionBlockEntity(); var bad=new net.minecraft.nbt.CompoundTag(); bad.putUUID("carnis:economy_hive",hive); corrupted.loadForTest(bad);
            level.testBlockEntities.put(p,corrupted); check(SeedFleshEconomy.owner(level,p)==null && !SeedFleshEconomy.legacyFleshAllowed(level,p),"corrupt NBT refused and cannot fall back"); level.testBlockEntities.put(p,restored);
            var disk=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(disk.spend(tx).state()==HiveSpendJournal.State.COMMITTED && disk.available(hive)==145,"commit persisted");
            var failure=new BlockPos(6,64,0); var before=soil(level,failure); level.testSetBlockSucceeds=false;
            check(!SeedFleshEconomy.seed(level,host,failure,before),"failed set"); level.testSetBlockSucceeds=true;
            check(data.available(hive)==140 && data.held(hive)==5 && data.hasPendingSpend(hive,HiveSpendJournal.Action.SEED_FLESH),"failed after start held");
            var another=new BlockPos(7,64,0); var anotherOld=soil(level,another); int calls=level.testSetCalls;
            check(!SeedFleshEconomy.seed(level,host,another,anotherOld) && level.testSetCalls==calls,"uncertain operation blocks retry");
            var hold=data.spendEntries().stream().filter(e->e.plan().action()==HiveSpendJournal.Action.SEED_FLESH && e.state()==HiveSpendJournal.State.HELD).findFirst().orElseThrow();
            var loaded=HiveEconomyData.openExisting(root.resolve("data/carnis_hive_economy_v6.dat"));
            check(loaded.spend(hold.plan().transaction()).state()==HiveSpendJournal.State.HELD && loaded.claimsSeedPosition(failure.asLong()),"hold and fast claim restored after reload");
            check(data.settleSpend(hold.plan().transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"test manually reconciles known stub failure"); data.flushDurably();
            level.testSetThrowsAfter=true;
            check(!SeedFleshEconomy.seed(level,host,another,anotherOld),"callback exception returned failure"); level.testSetThrowsAfter=false;
            check(data.held(hive)==5 && SeedFleshEconomy.owner(level,another)==null && level.getBlockState(another).is(ModBlocks.LIVING_FLESH.get())
                    && !SeedFleshEconomy.legacyFleshAllowed(level,another),"exception leaves hold and prevents legacy growth of unowned changed block");
            System.out.println("SeedFleshEconomyTest: PASS (stubbed world, fake NBT and disk)");
        } finally {
            try(var paths=Files.walk(root)) { paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception e){throw new RuntimeException(e);}}); }
        }
    }
}
