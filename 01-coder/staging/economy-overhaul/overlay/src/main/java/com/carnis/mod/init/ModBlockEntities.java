package com.carnis.mod.init;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.HiveEyeBlockEntity;
import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.block.entity.SporeSproutBlockEntity;
import com.carnis.mod.block.entity.SporeBloomerBlockEntity;
import com.carnis.mod.block.entity.NeuralMossBlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModBlockEntities {
    public static final DeferredRegister<BlockEntityType<?>> BLOCK_ENTITY_TYPES =
            DeferredRegister.create(
                    ForgeRegistries.BLOCK_ENTITY_TYPES,
                    CarnisMod.MOD_ID
            );

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.GastricBasinAnchorBlockEntity>> GASTRIC_BASIN_ANCHOR =
            BLOCK_ENTITY_TYPES.register("gastric_basin_anchor", () -> BlockEntityType.Builder.of(
                    com.carnis.mod.block.entity.GastricBasinAnchorBlockEntity::new, ModBlocks.GASTRIC_BASIN_ANCHOR.get()).build(null));

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.BiomassRemainsBlockEntity>> BIOMASS_REMAINS =
            BLOCK_ENTITY_TYPES.register("biomass_remains", () -> BlockEntityType.Builder.of(
                    com.carnis.mod.block.entity.BiomassRemainsBlockEntity::new, ModBlocks.BIOMASS_REMAINS.get()).build(null));

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.EyeRelayBlockEntity>> EYE_RELAY =
            BLOCK_ENTITY_TYPES.register("eye_relay", () -> BlockEntityType.Builder.of(
                    com.carnis.mod.block.entity.EyeRelayBlockEntity::new, ModBlocks.EYE_RELAY.get()).build(null));

    public static final RegistryObject<BlockEntityType<PulsingHeartBlockEntity>>
            PULSING_HEART = BLOCK_ENTITY_TYPES.register(
                    "pulsing_heart",
                    () -> BlockEntityType.Builder.of(
                            PulsingHeartBlockEntity::new,
                            ModBlocks.PULSING_HEART.get()
                    ).build(null)
            );

    public static final RegistryObject<BlockEntityType<HiveEyeBlockEntity>>
            HIVE_EYE = BLOCK_ENTITY_TYPES.register(
                    "hive_eye",
                    () -> BlockEntityType.Builder.of(
                            HiveEyeBlockEntity::new,
                            ModBlocks.HIVE_EYE.get()
                    ).build(null)
            );

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.FleshBulbBlockEntity>> FLESH_BULB =
            BLOCK_ENTITY_TYPES.register("flesh_bulb", () -> BlockEntityType.Builder.of(
                    com.carnis.mod.block.entity.FleshBulbBlockEntity::new, ModBlocks.FLESH_BULB.get()).build(null));

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.StomachPoolBlockEntity>> STOMACH_POOL =
            BLOCK_ENTITY_TYPES.register("stomach_pool", () -> BlockEntityType.Builder.of(com.carnis.mod.block.entity.StomachPoolBlockEntity::new, ModBlocks.STOMACH_POOL.get()).build(null));
    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.NervePillarBlockEntity>> NERVE_PILLAR =
            BLOCK_ENTITY_TYPES.register("nerve_pillar", () -> BlockEntityType.Builder.of(com.carnis.mod.block.entity.NervePillarBlockEntity::new, ModBlocks.NERVE_PILLAR.get()).build(null));

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.PustuleClusterBlockEntity>> PUSTULE_CLUSTER =
            BLOCK_ENTITY_TYPES.register("pustule_cluster", () -> BlockEntityType.Builder.of(com.carnis.mod.block.entity.PustuleClusterBlockEntity::new, ModBlocks.PUSTULE_CLUSTER.get()).build(null));

    public static final RegistryObject<BlockEntityType<NeuralMossBlockEntity>> NEURAL_MOSS =
            BLOCK_ENTITY_TYPES.register("neural_moss", () -> BlockEntityType.Builder.of(
                    NeuralMossBlockEntity::new, ModBlocks.NEURAL_MOSS.get()).build(null));

    public static final RegistryObject<BlockEntityType<SporeSproutBlockEntity>> SPORE_SPROUT =
            BLOCK_ENTITY_TYPES.register("spore_sprout", () -> BlockEntityType.Builder.of(
                    SporeSproutBlockEntity::new, ModBlocks.SPORE_SPROUT.get()).build(null));

    public static final RegistryObject<BlockEntityType<SporeBloomerBlockEntity>> SPORE_BLOOMER =
            BLOCK_ENTITY_TYPES.register("spore_bloomer", () -> BlockEntityType.Builder.of(
                    SporeBloomerBlockEntity::new, ModBlocks.SPORE_BLOOMER.get()).build(null));

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.AbyssalMawBlockEntity>> ABYSSAL_MAW =
            BLOCK_ENTITY_TYPES.register("abyssal_maw", () -> BlockEntityType.Builder.of(
                    com.carnis.mod.block.entity.AbyssalMawBlockEntity::new, ModBlocks.ABYSSAL_MAW.get()).build(null));

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.AllSeeingEyeBlockEntity>> ALL_SEEING_EYE =
            BLOCK_ENTITY_TYPES.register("all_seeing_eye", () -> BlockEntityType.Builder.of(
                    com.carnis.mod.block.entity.AllSeeingEyeBlockEntity::new, ModBlocks.ALL_SEEING_EYE.get()).build(null));

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.SentinelBeaconBlockEntity>> SENTINEL_SPIRE =
            BLOCK_ENTITY_TYPES.register("sentinel_spire", () -> BlockEntityType.Builder.of(
                    com.carnis.mod.block.entity.SentinelBeaconBlockEntity::new, ModBlocks.SENTINEL_SPIRE.get()).build(null));

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.NerveDomeCoreBlockEntity>> NERVE_DOME_CORE =
            BLOCK_ENTITY_TYPES.register("nerve_dome_core", () -> BlockEntityType.Builder.of(
                    com.carnis.mod.block.entity.NerveDomeCoreBlockEntity::new, ModBlocks.NERVE_DOME_CORE.get()).build(null));

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.ThornWhipBlockEntity>> THORN_WHIP =
            BLOCK_ENTITY_TYPES.register("thorn_whip", () -> BlockEntityType.Builder.of(
                    com.carnis.mod.block.entity.ThornWhipBlockEntity::new, ModBlocks.THORN_WHIP.get()).build(null));

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.HiveStructureBlockEntity>> HIVE_STRUCTURE =
            BLOCK_ENTITY_TYPES.register("hive_structure", () -> BlockEntityType.Builder.of(
                    com.carnis.mod.block.entity.HiveStructureBlockEntity::new,
                    ModBlocks.SYNAPTIC_PYLON.get(),
                    ModBlocks.RIB_BARRICADE.get(), ModBlocks.SPORE_TENDRILS.get(),
                    ModBlocks.SPORE_TENDRILS_PLANT.get(), ModBlocks.CHARRED_FLESH.get(),
                    ModBlocks.HIVE_MEMBRANE.get(), ModBlocks.CALCIFIED_STONE.get(),
                    ModBlocks.POROUS_BONE_BLOCK.get(), ModBlocks.VEINED_SOIL.get(),
                    ModBlocks.NECROTIC_LOG.get(), ModBlocks.SPORE_MEMBRANE_LEAVES.get()).build(null));

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.FleshTransitionBlockEntity>> FLESH_TRANSITION =
            BLOCK_ENTITY_TYPES.register("flesh_transition", () -> BlockEntityType.Builder.of(
                    com.carnis.mod.block.entity.FleshTransitionBlockEntity::new,
                    ModBlocks.LIVING_FLESH.get(), ModBlocks.CHARRED_FLESH.get(),
                    ModBlocks.FIREPROOF_FLESH.get(), ModBlocks.OSSIFIED_FLESH.get()).build(null));

    public static final RegistryObject<BlockEntityType<com.carnis.mod.block.entity.FleshVeinsBlockEntity>> FLESH_VEINS =
            BLOCK_ENTITY_TYPES.register("flesh_veins", () -> BlockEntityType.Builder.of(
                    com.carnis.mod.block.entity.FleshVeinsBlockEntity::new, ModBlocks.FLESH_VEINS.get()).build(null));

    private ModBlockEntities() {
    }

    public static void register(IEventBus modEventBus) {
        BLOCK_ENTITY_TYPES.register(modEventBus);
    }
}
