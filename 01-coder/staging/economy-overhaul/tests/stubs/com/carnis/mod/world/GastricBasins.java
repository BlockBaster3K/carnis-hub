package com.carnis.mod.world;
public final class GastricBasins {
    public static void onGastricAcidDeath(Object event) { }
    public static int basinKind(net.minecraft.server.level.ServerLevel level, net.minecraft.core.BlockPos pos) { return level.testBasinIntact ? level.testBasinRadius : 0; }
    public static boolean isBasinIntact(net.minecraft.server.level.ServerLevel level, net.minecraft.core.BlockPos pos) { return basinKind(level, pos) != 0; }
}
