package com.carnis.mod.event;
public final class InfectionHandler {
    public static boolean isInfected(net.minecraft.world.entity.LivingEntity entity) { return entity.getPersistentData().getBoolean("test_infected"); }
    public static final String STAGE="stage", ENVIRONMENT_INFECTED="environment", TENDRIL_INFECTED="tendril";
}
