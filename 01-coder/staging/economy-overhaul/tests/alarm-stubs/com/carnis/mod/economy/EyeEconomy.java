package com.carnis.mod.economy; import net.minecraft.core.BlockPos; import net.minecraft.server.level.ServerLevel; import net.minecraft.world.entity.LivingEntity; import java.util.UUID; public class EyeEconomy {
 public enum ReinforcementResult { SPAWNED, SKIPPED, UNCERTAIN }
 public static HiveOwnership.BlockBinding binding(ServerLevel l,BlockPos p){return l.eyes.get(p);}
 public static ReinforcementResult reinforce(ServerLevel l,BlockPos p,LivingEntity c,HiveSpendJournal.Action a,UUID h,UUID i,java.util.function.BooleanSupplier valid){
  if(!valid.getAsBoolean())return ReinforcementResult.SKIPPED;
  if(!HiveAlarmEconomy.eyeMatches(l,p,h,i))throw new AssertionError("foreign eye charged");
  l.attempts++;l.lastChild=c;
  if(l.uncertain) return ReinforcementResult.UNCERTAIN;
  if(l.throwSpawn) throw new IllegalStateException("injected");
  l.spawns++;return ReinforcementResult.SPAWNED;
 }
}
