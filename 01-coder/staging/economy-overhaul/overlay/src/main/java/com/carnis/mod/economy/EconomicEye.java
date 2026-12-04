package com.carnis.mod.economy;
import java.util.UUID;
/** Identity-bearing block entity implemented by both eye variants. */
public interface EconomicEye {
    boolean isRemoved();
    boolean economicIdentityValid();
    UUID economicHiveId();
    UUID economicInstanceId();
    boolean bindEconomicIdentity(UUID hive, UUID instance);
}
