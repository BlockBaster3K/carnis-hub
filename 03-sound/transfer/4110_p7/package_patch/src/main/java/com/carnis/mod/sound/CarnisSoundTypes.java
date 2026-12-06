package com.carnis.mod.sound;

import com.carnis.mod.init.ModSounds;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.world.level.block.SoundType;

/** SoundType factory for the mod's organic blocks. */
public final class CarnisSoundTypes {
    private CarnisSoundTypes() { }

    /**
     * Must be called from a deferred block-registration supplier, after the sound registry objects exist.
     * SoundType argument order: break, step, place, hit, fall.
     */
    public static SoundType membrane() {
        return new SoundType(1.0F, 1.0F,
                ModSounds.HIVE_BLOCK_BREAK.get(),
                ModSounds.HIVE_MEMBRANE_STEP.get(),
                ModSounds.HIVE_MEMBRANE_PLACE.get(),
                ModSounds.COMBAT_FLESH_HIT.get(),
                ModSounds.HIVE_MEMBRANE_STEP.get());
    }

    // Пакет 7 «Дальнее»: четыре типа ткани вместо одного `organic()` — у каждого свой разрыв, шаг и постановка.

    /** Мягкая ткань: разрыв с «треском» ткани, мягкий шаг, мягкая постановка. */
    public static SoundType fleshSoft() {
        return flesh(ModSounds.FLESH_SOFT_BREAK.get(), ModSounds.FLESH_SOFT_STEP.get(), ModSounds.FLESH_SOFT_PLACE.get());
    }

    /** Плотная ткань: глухой «хлопок» разрыва, тяжёлый шаг, плотная постановка. */
    public static SoundType fleshDense() {
        return flesh(ModSounds.FLESH_DENSE_BREAK.get(), ModSounds.FLESH_DENSE_STEP.get(), ModSounds.FLESH_DENSE_PLACE.get());
    }

    /** Мокрая ткань: мокрый разрыв, чавкающий шаг, мокрая постановка. */
    public static SoundType fleshWet() {
        return flesh(ModSounds.FLESH_WET_BREAK.get(), ModSounds.FLESH_WET_STEP.get(), ModSounds.FLESH_WET_PLACE.get());
    }

    /** Окостеневшая ткань: хруст разрыва, сухой шаг, костяной стук постановки. */
    public static SoundType fleshCrunch() {
        return flesh(ModSounds.FLESH_CRUNCH_BREAK.get(), ModSounds.FLESH_CRUNCH_STEP.get(), ModSounds.FLESH_CRUNCH_PLACE.get());
    }

    private static SoundType flesh(SoundEvent breakSound, SoundEvent stepSound, SoundEvent placeSound) {
        return new SoundType(1.0F, 1.0F, breakSound, stepSound, placeSound,
                ModSounds.COMBAT_FLESH_HIT.get(), stepSound);
    }
}
