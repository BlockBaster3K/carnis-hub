package net.minecraftforge.event;
public final class ForgeEventFactory {
    public static Runnable testMobGriefingHook;
    public static int testMobGriefingCalls;
    public static boolean getMobGriefingEvent(net.minecraft.server.level.ServerLevel level, net.minecraft.world.entity.Mob mob) {
        testMobGriefingCalls++; if (testMobGriefingHook != null) testMobGriefingHook.run(); return level.testGriefing;
    }
}
