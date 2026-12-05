package com.carnis.mod.economy;
import java.util.UUID;
/** Identity-bearing block entity implemented by both eye variants. */
public interface EconomicEye {
    /** Stable mod-owned bridge: never reuse a Minecraft-mapped method name. */
    boolean economicEyeRemoved();
    boolean economicIdentityValid();
    UUID economicHiveId();
    UUID economicInstanceId();
    boolean bindEconomicIdentity(UUID hive, UUID instance);
}
