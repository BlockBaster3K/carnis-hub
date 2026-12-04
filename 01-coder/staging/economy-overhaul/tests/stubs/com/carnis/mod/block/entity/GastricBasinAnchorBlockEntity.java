package com.carnis.mod.block.entity;
import com.carnis.mod.economy.BasinAnchorIdentity;
import java.util.UUID;
public final class GastricBasinAnchorBlockEntity {
    private BasinAnchorIdentity identity = new BasinAnchorIdentity();
    private com.carnis.mod.economy.BasinAssemblyProgress progress = new com.carnis.mod.economy.BasinAssemblyProgress();
    public boolean removed;
    public boolean isRemoved() { return removed; }
    public boolean economicIdentityValid() { return identity.isValid(); }
    public UUID economicHiveId() { return identity.hive(); }
    public UUID economicInstanceId() { return identity.instance(); }
    public Long centerPosition() { return identity.center(); }
    public boolean assemblyValid() { return progress.isValid(); }
    public int preyCount() { return progress.preyCount(); }
    public int sacrificeTypeCount() { return progress.typeCount(); }
    public int notePrey() { return progress.notePrey(); }
    public int noteSacrifice(String key) { return progress.noteType(key); }
    public boolean resetAssembly() { return progress.reset(); }
    public boolean bindEconomicIdentity(UUID hive, UUID instance, long center) { return identity.bind(hive, instance, center); }
}
