package com.carnis.mod.block.entity;
import com.carnis.mod.economy.HiveNodeIdentity;
import java.util.UUID;
public class SentinelBeaconBlockEntity {
    private final HiveNodeIdentity id = HiveNodeIdentity.unboundBlock();
    public boolean removed;
    public boolean isRemoved() { return removed; }
    public boolean economicIdentityValid() { return id.isValid(); }
    public UUID economicHiveId() { return id.hive(); }
    public UUID economicInstanceId() { return id.instance(); }
    public boolean bindEconomicIdentity(UUID hive, UUID instance) { return id.bind(hive, instance); }
}
