package com.carnis.mod.economy;

import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.SpawnGroupData;
import java.util.UUID;

/** Only vanilla natural packs get a new source; never replace foreign group data. */
public final class NaturalSpawnSource {
    private NaturalSpawnSource() { }
    private record Group(UUID source) implements SpawnGroupData { }
    public static SpawnGroupData group(MobSpawnType reason, SpawnGroupData existing, UUID entity) {
        if (reason != MobSpawnType.NATURAL || existing != null) return existing;
        return new Group(entity);
    }
    public static UUID source(MobSpawnType reason, SpawnGroupData group) {
        return reason == MobSpawnType.NATURAL && group instanceof Group natural ? natural.source() : null;
    }
}
