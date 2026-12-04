package com.carnis.mod.block.entity;
import com.carnis.mod.economy.HiveNodeIdentity;
import java.util.UUID;
import net.minecraft.nbt.CompoundTag;
public class HiveStructureBlockEntity {
    private HiveNodeIdentity id = HiveNodeIdentity.unboundBlock();
    public boolean removed, failBind;
    public boolean isRemoved() { return removed; }
    public boolean economicIdentityValid() { return id.isValid(); }
    public UUID economicHiveId() { return id.hive(); }
    public UUID economicInstanceId() { return id.instance(); }
    public boolean bindEconomicRib(UUID hive, UUID instance) { return !failBind && id.bind(hive, instance); }
    public boolean bindEconomicBuffer(UUID hive, UUID tx) { return !failBind && id.bind(hive, tx); }
    public CompoundTag saveForTest() { var t = new CompoundTag(); id.write(t); return t; }
    public void loadForTest(CompoundTag t) { id = HiveNodeIdentity.readBlock(t); }
    public boolean bindEconomicPylon(UUID hive, UUID instance) { return !failBind && id.bind(hive, instance); }
}
