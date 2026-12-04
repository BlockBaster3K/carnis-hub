package com.carnis.mod.entity;
import net.minecraft.world.entity.LivingEntity;
import java.util.UUID;
public class CerebralNexusEntity extends LivingEntity {
    public UUID hive;
    public boolean identityValid = true;
    public UUID economicHiveId() { return hive; }
    public boolean economicIdentityValid() { return identityValid; }
}
