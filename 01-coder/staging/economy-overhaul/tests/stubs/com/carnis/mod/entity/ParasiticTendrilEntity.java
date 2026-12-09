package com.carnis.mod.entity;
public class ParasiticTendrilEntity extends net.minecraft.world.entity.Mob {
 private boolean excluded;
 public void excludeManualBootstrap(){excluded=true;}
 public boolean manualBootstrapExcluded(){return excluded;}
}
