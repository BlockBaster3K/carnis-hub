package com.carnis.mod.block.entity;
import com.carnis.mod.economy.HiveNodeIdentity;
import net.minecraft.nbt.CompoundTag;
import java.util.UUID;
public class FleshTransitionBlockEntity {
    public boolean removed;
    private HiveNodeIdentity identity = HiveNodeIdentity.unboundBlock();
    public boolean isRemoved() { return removed; }
    public boolean economicIdentityValid() { return identity.isValid(); }
    public UUID economicHiveId() { return identity.hive(); }
    public UUID economicInstanceId() { return identity.instance(); }
    public boolean bindEconomicIdentity(UUID hive, UUID id) { return identity.bind(hive,id); }
    public CompoundTag saveForTest() { var tag = new CompoundTag(); identity.write(tag); return tag; }
    public void loadForTest(CompoundTag tag) { identity = HiveNodeIdentity.readBlock(tag); }
}
