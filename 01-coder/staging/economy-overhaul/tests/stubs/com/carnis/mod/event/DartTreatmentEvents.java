package com.carnis.mod.event;
public final class DartTreatmentEvents { public static boolean isMutating(net.minecraft.world.entity.Mob mob) { return mob.getPersistentData().getBoolean("test_mutating"); } }
