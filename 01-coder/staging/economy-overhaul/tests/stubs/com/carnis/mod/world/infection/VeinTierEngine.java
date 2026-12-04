package com.carnis.mod.world.infection; import net.minecraft.server.level.ServerLevel; import net.minecraft.core.BlockPos;
public class VeinTierEngine { public static int calls; public static Runnable hook; public static void onChildGrown(ServerLevel l,BlockPos p,BlockPos c){ calls++; if(hook!=null) hook.run(); } }
