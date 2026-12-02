package com.carnis.mod.entity;

import com.carnis.mod.init.ModSounds;
import net.minecraft.sounds.SoundEvent;
import net.minecraftforge.registries.RegistryObject;

import java.util.Map;

/**
 * Звуковой набор пары A/B волны 2: у B-вариантов своих .ogg нет,
 * поэтому обе редакции звучат одним сетом (ambient/attack/hurt/death).
 * Ключ карты — базовый modelId без суффикса _b.
 */
public final class Wave2Sounds {
    public record SoundSet(RegistryObject<SoundEvent> ambient, RegistryObject<SoundEvent> attack,
                           RegistryObject<SoundEvent> hurt, RegistryObject<SoundEvent> death) { }

    private static final Map<String, SoundSet> SETS = Map.of(
            "infected_enderman", new SoundSet(ModSounds.INFECTED_ENDERMAN_AMBIENT, ModSounds.INFECTED_ENDERMAN_ATTACK,
                    ModSounds.INFECTED_ENDERMAN_HURT, ModSounds.INFECTED_ENDERMAN_DEATH),
            "infected_slime", new SoundSet(ModSounds.INFECTED_SLIME_AMBIENT, ModSounds.INFECTED_SLIME_ATTACK,
                    ModSounds.INFECTED_SLIME_HURT, ModSounds.INFECTED_SLIME_DEATH),
            "infected_vindicator", new SoundSet(ModSounds.INFECTED_VINDICATOR_AMBIENT, ModSounds.INFECTED_VINDICATOR_ATTACK,
                    ModSounds.INFECTED_VINDICATOR_HURT, ModSounds.INFECTED_VINDICATOR_DEATH),
            "infected_pillager", new SoundSet(ModSounds.INFECTED_PILLAGER_AMBIENT, ModSounds.INFECTED_PILLAGER_ATTACK,
                    ModSounds.INFECTED_PILLAGER_HURT, ModSounds.INFECTED_PILLAGER_DEATH),
            "infected_witch", new SoundSet(ModSounds.INFECTED_WITCH_AMBIENT, ModSounds.INFECTED_WITCH_ATTACK,
                    ModSounds.INFECTED_WITCH_HURT, ModSounds.INFECTED_WITCH_DEATH),
            "infected_evoker", new SoundSet(ModSounds.INFECTED_EVOKER_AMBIENT, ModSounds.INFECTED_EVOKER_ATTACK,
                    ModSounds.INFECTED_EVOKER_HURT, ModSounds.INFECTED_EVOKER_DEATH),
            "infected_ravager", new SoundSet(ModSounds.INFECTED_RAVAGER_AMBIENT, ModSounds.INFECTED_RAVAGER_ATTACK,
                    ModSounds.INFECTED_RAVAGER_HURT, ModSounds.INFECTED_RAVAGER_DEATH)
    );

    private static final SoundSet FALLBACK =
            new SoundSet(ModSounds.HIVE_SPAWN_IDLE, ModSounds.HIVE_SPAWN_ATTACK,
                    ModSounds.HIVE_SPAWN_HURT, ModSounds.HIVE_SPAWN_DEATH);

    public static SoundSet of(String baseModelId) {
        return SETS.getOrDefault(baseModelId, FALLBACK);
    }

    private Wave2Sounds() {
    }
}
