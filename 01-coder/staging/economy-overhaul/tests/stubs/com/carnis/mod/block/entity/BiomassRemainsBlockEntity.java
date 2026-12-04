package com.carnis.mod.block.entity;
import java.util.UUID;
import com.carnis.mod.economy.PreyYieldPolicy;
public class BiomassRemainsBlockEntity {
    public UUID prey; public PreyYieldPolicy.Size size; public boolean removed;
    public boolean markVictim(net.minecraft.server.level.ServerLevel level, net.minecraft.world.entity.LivingEntity victim) {
        var a = com.carnis.mod.economy.PreyClassifier.classify(victim);
        if (removed || prey != null || a.size() == null) return false;
        prey = victim.getUUID(); size = a.size(); return true;
    }
    public boolean isRemoved() { return removed; }
    public UUID prey() { return prey; }
    public PreyYieldPolicy.Size preySize() { return size; }
}
