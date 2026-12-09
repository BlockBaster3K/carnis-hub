package com.carnis.mod.block.entity;
import net.minecraft.core.BlockPos;
public class PulsingHeartBlockEntity {
    public java.util.UUID hive, instance;
    public boolean identityValid = true;
    public long testOrganSavings;
    public long organGrowthSavings(net.minecraft.server.level.ServerLevel level, com.carnis.mod.economy.HiveEconomyData data) { return testOrganSavings; }
    public boolean testManualPending;
    public boolean manualPlacementPending() { return testManualPending; }
    public java.util.UUID economicHiveId() { return hive; }
    public java.util.UUID economicInstanceId() { return instance; }
    public boolean bindEconomicIdentity(java.util.UUID h, java.util.UUID i) { if (hive != null) return false; hive = h; instance = i; return true; }
    public boolean economicIdentityValid() { return identityValid; }
    public long biomass;
    public Runnable testAddHook; public boolean testAddThrows;
    public long getBiomass() { return biomass; }
    public boolean removed;
    private final BlockPos pos;
    public PulsingHeartBlockEntity(BlockPos pos) { this.pos = pos; }
    public boolean isRemoved() { return removed; }
    public BlockPos getBlockPos() { return pos; }
    public void addBiomass(long value) { biomass += value; if(testAddHook!=null)testAddHook.run(); if(testAddThrows)throw new IllegalStateException("injected after credit"); }
}
