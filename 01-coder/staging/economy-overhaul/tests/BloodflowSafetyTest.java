import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.capability.biomass.PlayerBiomassData;
import com.carnis.mod.economy.*;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.world.BloodflowTransfer;
import com.carnis.mod.world.BloodflowTransfer.Result;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.nbt.NbtIo;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.Permission;
import java.util.UUID;

@SuppressWarnings("removal")
public final class BloodflowSafetyTest {
 static void check(boolean ok,String msg){if(!ok)throw new AssertionError(msg);}
 static PlayerBiomassData player(long value){var p=new PlayerBiomassData();p.setBiomassPoints(value);return p;}
 static PulsingHeartBlockEntity heart(ServerLevel l,BlockPos p){var h=new PulsingHeartBlockEntity(p);l.testStates.put(p,ModBlocks.PULSING_HEART.get().defaultBlockState());l.testBlockEntities.put(p,h);return h;}
 static ServerLevel level(Path root){return new ServerLevel(new MinecraftServer(root),"overworld");}
 public static void main(String[]args)throws Exception {
  var root=Files.createTempDirectory("bloodflow-safety-");
  try{
   var l=level(root.resolve("legacy"));var pos=new BlockPos(0,64,0);var h=heart(l,pos);var p=player(900);
   l.testStates.put(pos,new net.minecraft.world.level.block.state.BlockState());
   check(BloodflowTransfer.toLegacyHeart(l,pos,p,100)==Result.HEART_UNAVAILABLE && p.getBiomassPoints()==900,"stale BE without heart block");
   l.testStates.put(pos,ModBlocks.PULSING_HEART.get().defaultBlockState());
   Result[] nested={null};h.testAddHook=()->nested[0]=BloodflowTransfer.toLegacyHeart(l,pos,p,100);
   check(BloodflowTransfer.toLegacyHeart(l,pos,p,100)==Result.SUCCESS && nested[0]==Result.HEART_UNAVAILABLE
      && h.biomass==100 && p.getBiomassPoints()==800,"reentrant same player cannot debit twice");h.testAddHook=null;
   var builder=new Mob();var seed=UUID.randomUUID();check(HiveFocusGame.infect(l,seed,builder,new BlockPos(50,64,0)),"hive fixture");
   var data=HiveEconomyStore.attachExisting(l);var hive=data.starter(seed).plan().hive();var stale=UUID.randomUUID();
   check(data.bindBlock(pos.asLong(),stale,hive,HiveOwnership.BlockKind.HEART),"stale index fixture");
   check(BloodflowTransfer.toLegacyHeart(l,pos,p,100)==Result.WRONG_ECONOMY && p.getBiomassPoints()==800,"unbound NBT cannot hide owned index");
   check(data.removeBlock(pos.asLong(),stale),"clear index");
   var claim=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),hive,HiveSpendJournal.Action.INFECT_BLOCK,pos.above().asLong(),UUID.randomUUID());
   check(data.beginSpend(claim)==HiveSpendJournal.Result.APPLIED,"neighbor claim");
   check(BloodflowTransfer.toLegacyHeart(l,pos,p,100)==Result.WRONG_ECONOMY && p.getBiomassPoints()==800,"neighbor claim blocks legacy");
   check(data.settleSpend(claim.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release claim");
   h.testAddHook=()->l.testBlockEntities.put(pos,new PulsingHeartBlockEntity(pos));
   check(BloodflowTransfer.toLegacyHeart(l,pos,p,100)==Result.UNCERTAIN && p.getBiomassPoints()==700 && h.biomass==200,"replacement after debit is uncertain, not refunded");
   check(BloodflowTransfer.toLegacyHeart(l,pos,p,100)==Result.UNCERTAIN && p.getBiomassPoints()==700,"uncertain player blocked from retry in same session");
   var other=player(300);check(BloodflowTransfer.toLegacyHeart(l,pos,other,100)==Result.SUCCESS && other.getBiomassPoints()==200,"other player unaffected");
   var ex=player(250);var throwing=(PulsingHeartBlockEntity)l.getBlockEntity(pos);throwing.testAddThrows=true;
   check(BloodflowTransfer.toLegacyHeart(l,pos,ex,100)==Result.UNCERTAIN && ex.getBiomassPoints()==150 && throwing.biomass==200,"legacy exception after credit is not refunded");
   throwing.testAddThrows=false;check(BloodflowTransfer.toLegacyHeart(l,pos,ex,100)==Result.UNCERTAIN && ex.getBiomassPoints()==150,"legacy exception locks retries");
   var missing=level(root.resolve("missing"));var mp=new BlockPos(1,64,0);heart(missing,mp);var pm=player(100);
   Files.createDirectories(root.resolve("missing/data"));Files.createFile(root.resolve("missing/data/carnis_hive_economy_v6.initialized"));
   check(BloodflowTransfer.toLegacyHeart(missing,mp,pm,100)==Result.WRONG_ECONOMY && pm.getBiomassPoints()==100,"missing initialized economy denies legacy fallback");
   var b=level(root.resolve("bound"));var bp=new BlockPos(3,64,0);var bh=heart(b,bp);check(HiveHeartExperiment.activate(b,bp).startsWith("OK "),"bound setup");
   var bd=HiveEconomyStore.attachExisting(b);var bhive=bh.hive;var wallet=player(1000);var file=root.resolve("bound/data/carnis_hive_economy_v6.dat");
   check(BloodflowTransfer.toLegacyHeart(b,bp,wallet,200)==Result.SUCCESS && wallet.getBiomassPoints()==800,"bound transfer");
   check(HiveEconomyData.openExisting(file).available(bhive)==350,"successful credit flushed before success");
   var clone=new PulsingHeartBlockEntity(bp);clone.hive=bh.hive;clone.instance=bh.instance;b.testBlockEntities.put(bp,clone);
   check(HiveHeartExperiment.checked(b,bh)==null && HiveHeartExperiment.offer(b,bh,wallet,100)==Result.WRONG_ECONOMY
      && wallet.getBiomassPoints()==800,"stale heart cannot operate through same-ID replacement");b.testBlockEntities.put(bp,bh);
   var hold=HiveSpendJournal.Plan.initialPriceAt(UUID.randomUUID(),bhive,HiveSpendJournal.Action.INFECT_BLOCK,bp.asLong(),UUID.randomUUID());
   check(bd.beginSpend(hold)==HiveSpendJournal.Result.APPLIED,"bound heart claim fixture");
   check(BloodflowTransfer.toLegacyHeart(b,bp,wallet,100)==Result.WRONG_ECONOMY && wallet.getBiomassPoints()==800,"bound claimed heart blocked");
   check(bd.settleSpend(hold.transaction(),HiveSpendJournal.Evidence.FAILED_WITHOUT_EFFECT)==HiveSpendJournal.Result.APPLIED,"release bound claim");bd.flushDurably();
   NbtIo.failWrites=true;try{check(BloodflowTransfer.toLegacyHeart(b,bp,wallet,100)==Result.UNCERTAIN,"write failure reported uncertain");}finally{NbtIo.failWrites=false;}
   check(wallet.getBiomassPoints()==700 && bd.isWriteFailed() && HiveEconomyData.openExisting(file).available(bhive)==350,"failed before publication: no unsafe refund, old snapshot retained");
   check(BloodflowTransfer.toLegacyHeart(b,bp,wallet,100)==Result.UNCERTAIN && wallet.getBiomassPoints()==700,"uncertain bound wallet not debited twice");
   var c=level(root.resolve("post-move"));var cp=new BlockPos(5,64,0);var ch=heart(c,cp);check(HiveHeartExperiment.activate(c,cp).startsWith("OK "),"post-rename fixture");
   var cd=HiveEconomyStore.attachExisting(c);cd.flushDurably();var payer=player(300);Path dir=root.resolve("post-move/data").toAbsolutePath();Path cf=dir.resolve("carnis_hive_economy_v6.dat");
   SecurityManager previous=System.getSecurityManager();
   try {
    System.setSecurityManager(new SecurityManager(){@Override public void checkPermission(Permission permission){}
      @Override public void checkRead(String path){if(Path.of(path).toAbsolutePath().normalize().equals(dir))throw new SecurityException("after atomic move");}});
    check(BloodflowTransfer.toLegacyHeart(c,cp,payer,100)==Result.UNCERTAIN,"post-rename failure uncertain");
   }finally{System.setSecurityManager(previous);}
   check(payer.getBiomassPoints()==200 && cd.isWriteFailed() && HiveEconomyData.openExisting(cf).available(ch.hive)==250,
      "post-rename failure may already contain credit; no refund");
   check(BloodflowTransfer.toLegacyHeart(c,cp,payer,100)==Result.UNCERTAIN && payer.getBiomassPoints()==200,"post-rename retry blocked");
   System.out.println("BloodflowSafetyTest: PASS (actual transfers, fake NBT and simulated callbacks/write failures)");
  }finally{NbtIo.failWrites=false;try(var paths=Files.walk(root)){paths.sorted(java.util.Comparator.reverseOrder()).forEach(p->{try{Files.deleteIfExists(p);}catch(Exception ex){throw new RuntimeException(ex);}});}}
 }
}
