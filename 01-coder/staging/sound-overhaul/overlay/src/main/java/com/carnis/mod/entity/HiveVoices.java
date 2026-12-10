package com.carnis.mod.entity;

import com.carnis.mod.init.ModSounds;
import net.minecraft.sounds.SoundEvent;
import net.minecraftforge.registries.RegistryObject;

/**
 * Голоса существ Улья: одна строка на существо, четыре роли (покой, атака, хурт, смерть).
 * Наборы зарегистрированы в {@link ModSounds} (Пакет 0), файлы лежат в банке.
 * {@code null} в строке — роли у существа нет: метод вернёт {@code null}, и звук не играется.
 * Sound 4.11.0-p2.
 */
public enum HiveVoices {
    INFECTED_SPIDER(ModSounds.INFECTED_CAVE_SPIDER_AMBIENT, null, ModSounds.INFECTED_CAVE_SPIDER_HURT, ModSounds.INFECTED_CAVE_SPIDER_DEATH),
    MAGGOT(ModSounds.INFECTED_SILVERFISH_AMBIENT, null, ModSounds.INFECTED_SILVERFISH_HURT, ModSounds.INFECTED_SILVERFISH_DEATH),
    LARVA(ModSounds.INFECTED_ENDERMITE_AMBIENT, null, ModSounds.INFECTED_ENDERMITE_HURT, ModSounds.INFECTED_ENDERMITE_DEATH),
    TENDRIL(null, null, ModSounds.INFECTED_MAGMA_CUBE_HURT, ModSounds.INFECTED_MAGMA_CUBE_DEATH),
    SENTINEL(ModSounds.INFECTED_VEX_AMBIENT, null, ModSounds.INFECTED_VEX_HURT, ModSounds.INFECTED_VEX_DEATH),
    NEXUS(ModSounds.INFECTED_WARDEN_AMBIENT, null, ModSounds.INFECTED_WARDEN_HURT, ModSounds.INFECTED_WARDEN_DEATH),
    INFECTED_ZOMBIE(ModSounds.INFECTED_HUSK_AMBIENT, ModSounds.INFECTED_HUSK_ATTACK, ModSounds.INFECTED_HUSK_HURT, ModSounds.INFECTED_HUSK_DEATH),
    INFECTED_CREEPER(ModSounds.INFECTED_CREAKING_AMBIENT, null, ModSounds.INFECTED_CREAKING_HURT, ModSounds.INFECTED_CREAKING_DEATH),
    SKYSTALKER(null, null, ModSounds.INFECTED_PHANTOM_HURT, ModSounds.INFECTED_PHANTOM_DEATH),
    INFECTED_SKELETON(ModSounds.INFECTED_STRAY_AMBIENT, null, ModSounds.INFECTED_STRAY_HURT, ModSounds.INFECTED_STRAY_DEATH),
    ;

    private final RegistryObject<SoundEvent> ambient;
    private final RegistryObject<SoundEvent> attack;
    private final RegistryObject<SoundEvent> hurt;
    private final RegistryObject<SoundEvent> death;

    HiveVoices(RegistryObject<SoundEvent> ambient, RegistryObject<SoundEvent> attack,
               RegistryObject<SoundEvent> hurt, RegistryObject<SoundEvent> death) {
        this.ambient = ambient;
        this.attack = attack;
        this.hurt = hurt;
        this.death = death;
    }

    /** Покой. */
    public SoundEvent ambient() { return ambient == null ? null : ambient.get(); }

    /** Атака. */
    public SoundEvent attack() { return attack == null ? null : attack.get(); }

    /** Хурт. */
    public SoundEvent hurt() { return hurt == null ? null : hurt.get(); }

    /** Смерть. */
    public SoundEvent death() { return death == null ? null : death.get(); }
}
