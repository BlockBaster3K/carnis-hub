package com.carnis.mod.init;

import com.carnis.mod.CarnisMod;
import net.minecraft.core.particles.ParticleType;
import net.minecraft.core.particles.SimpleParticleType;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModParticles {
    public static final DeferredRegister<ParticleType<?>> PARTICLES =
            DeferredRegister.create(ForgeRegistries.PARTICLE_TYPES, CarnisMod.MOD_ID);
    public static final RegistryObject<SimpleParticleType> BIOMASS_SPARK =
            PARTICLES.register("biomass_spark", () -> new SimpleParticleType(false));

    public static final RegistryObject<SimpleParticleType> PURIFIER_FLAME =
            PARTICLES.register("purifier_flame", () -> new SimpleParticleType(false));

    /** Жерло Спорового Исполина: медленный подъём плотной миазмы. */
    public static final RegistryObject<SimpleParticleType> MIASMA_CLOUD =
            PARTICLES.register("miasma_cloud", () -> new SimpleParticleType(false));

    /** Жерло Спорового Исполина: вяло дрейфующая спора. */
    public static final RegistryObject<SimpleParticleType> SPORE_DRIFT =
            PARTICLES.register("spore_drift", () -> new SimpleParticleType(false));

    /** Художник, пакет ParticleFXSuite (4.6.0): поднимающийся пузырь желудочной кислоты. */
    public static final RegistryObject<SimpleParticleType> ACID_BUBBLE =
            PARTICLES.register("acid_bubble", () -> new SimpleParticleType(false));

    /** Художник, пакет ParticleFXSuite (4.6.0): брызги биомассы (мутация/всплески). */
    public static final RegistryObject<SimpleParticleType> BIO_SPLATTER =
            PARTICLES.register("bio_splatter", () -> new SimpleParticleType(false));

    /** Художник, пакет ParticleFXSuite (4.6.0): каустическая вспышка (короткое яркое "лоп"). */
    public static final RegistryObject<SimpleParticleType> CAUSTIC_POP =
            PARTICLES.register("caustic_pop", () -> new SimpleParticleType(false));

    /** Художник, пакет ParticleFXSuite (4.6.0): псионическая ударная волна (расходящееся кольцо). */
    public static final RegistryObject<SimpleParticleType> PSYCHIC_SHOCKWAVE =
            PARTICLES.register("psychic_shockwave", () -> new SimpleParticleType(false));

    /** Художник, пакет ParticleFXSuite (4.6.0): искра синапса (короткая искровая дуга). */
    public static final RegistryObject<SimpleParticleType> SYNAPSE_SPARK =
            PARTICLES.register("synapse_spark", () -> new SimpleParticleType(false));

    private ModParticles() { }

    public static void register(IEventBus bus) {
        PARTICLES.register(bus);
    }
}
