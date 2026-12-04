package com.carnis.mod.init;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.FleshBlock;
import com.carnis.mod.block.NervePillarBlock;
import com.carnis.mod.block.CreepingTendrilsBlock;
import com.carnis.mod.block.PustuleClusterBlock;
import com.carnis.mod.block.StomachPoolBlock;
import com.carnis.mod.block.SporeSproutBlock;
import com.carnis.mod.block.SporeBloomerBlock;
import com.carnis.mod.block.NeuralMossBlock;
import com.carnis.mod.block.HiveEyeBlock;
import com.carnis.mod.block.PulsingHeartBlock;
import com.carnis.mod.block.HiveMembraneBlock;
import com.carnis.mod.block.SynapseNodeBlock;
import com.carnis.mod.block.IncubationCystBlock;
import com.carnis.mod.block.PurifierLampBlock;
import com.carnis.mod.sound.CarnisSoundTypes;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.LeavesBlock;
import net.minecraft.world.level.block.RotatedPillarBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModBlocks {
    public static final DeferredRegister<Block> BLOCKS =
            DeferredRegister.create(ForgeRegistries.BLOCKS, CarnisMod.MOD_ID);

    public static final RegistryObject<com.carnis.mod.fluid.TaintedSludgeBlock> TAINTED_SLUDGE = BLOCKS.register(
            "tainted_sludge", () -> new com.carnis.mod.fluid.TaintedSludgeBlock(
                    BlockBehaviour.Properties.copy(Blocks.WATER).noLootTable()
                            .sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<com.carnis.mod.block.FleshVeinsBlock> FLESH_VEINS = BLOCKS.register(
            "flesh_veins", () -> new com.carnis.mod.block.FleshVeinsBlock(
                    BlockBehaviour.Properties.copy(Blocks.GLOW_LICHEN).randomTicks()
                            .sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<Block> BIOMASS_REMAINS = BLOCKS.register("biomass_remains",
            () -> new com.carnis.mod.block.BiomassRemainsBlock(BlockBehaviour.Properties.of()
                    .noCollission().noOcclusion().strength(0.2F).sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<Block> FLESH_BULB = BLOCKS.register("flesh_bulb",
            () -> new com.carnis.mod.block.FleshBulbBlock(BlockBehaviour.Properties.copy(Blocks.CRIMSON_ROOTS)
                    .noCollission().noOcclusion().sound(CarnisSoundTypes.organic())));
    public static final RegistryObject<Block> SINEW_SPIKES = BLOCKS.register("sinew_spikes",
            () -> new com.carnis.mod.block.SinewSpikesBlock(BlockBehaviour.Properties.copy(Blocks.STONE)
                    .noOcclusion().strength(0.5F).sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<Block> NERVE_PILLAR = BLOCKS.register(
            "nerve_pillar", () -> new NervePillarBlock(BlockBehaviour.Properties.of()
                    .noOcclusion().strength(2.0F).sound(CarnisSoundTypes.organic()).randomTicks()));

    public static final RegistryObject<Block> CREEPING_TENDRILS = BLOCKS.register(
            "creeping_tendrils", () -> new CreepingTendrilsBlock(
                    BlockBehaviour.Properties.copy(Blocks.LADDER).sound(CarnisSoundTypes.organic())));
    public static final RegistryObject<Block> PUSTULE_CLUSTER = BLOCKS.register(
            "pustule_cluster", () -> new PustuleClusterBlock(BlockBehaviour.Properties.of()
                    .noOcclusion().strength(0.5F).sound(CarnisSoundTypes.organic()).randomTicks()
                    .lightLevel(state -> !state.getValue(PustuleClusterBlock.BURST)
                            && state.getValue(PustuleClusterBlock.AGE) == 3 ? 5 : 0)));
    /** Identity-bearing ring cell for newly constructed gastric basins. */
    public static final RegistryObject<Block> GASTRIC_BASIN_ANCHOR = BLOCKS.register(
            "gastric_basin_anchor", () -> new com.carnis.mod.block.GastricBasinAnchorBlock(
                    BlockBehaviour.Properties.copy(Blocks.STONE).strength(0.8F, 1.5F)
                            .noLootTable().sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<Block> STOMACH_POOL = BLOCKS.register(
            "stomach_pool", () -> new StomachPoolBlock(BlockBehaviour.Properties.of()
                    .noOcclusion().strength(0.5F).sound(CarnisSoundTypes.organic()).randomTicks()));

    public static final RegistryObject<Block> SPORE_SPROUT = BLOCKS.register(
            "spore_sprout", () -> new SporeSproutBlock(
                    BlockBehaviour.Properties.copy(Blocks.STONE).noOcclusion().strength(0.2F)
                            .sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<Block> SPORE_BLOOMER = BLOCKS.register(
            "spore_bloomer", () -> new SporeBloomerBlock(
                    BlockBehaviour.Properties.of().noOcclusion().strength(0.8F)
                            .sound(CarnisSoundTypes.organic())));
    public static final RegistryObject<Block> CARNIS_WEB = BLOCKS.register("carnis_web",
            () -> new com.carnis.mod.block.CarnisWebBlock(BlockBehaviour.Properties.copy(Blocks.COBWEB)
                    .noLootTable().sound(CarnisSoundTypes.organic())));
    public static final RegistryObject<Block> NEURAL_MOSS = BLOCKS.register(
            "neural_moss", () -> new NeuralMossBlock(
                    BlockBehaviour.Properties.copy(Blocks.MOSS_CARPET).randomTicks()
                            .sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<Block> CHARRED_FLESH = BLOCKS.register(
            "charred_flesh",
            () -> new com.carnis.mod.block.CharredFleshBlock(BlockBehaviour.Properties.copy(Blocks.BASALT).strength(1.5F)
                    .sound(CarnisSoundTypes.organic()))
    );

    public static final RegistryObject<Block> LIVING_FLESH = BLOCKS.register(
            "living_flesh",
            () -> new FleshBlock(BlockBehaviour.Properties.of()
                    .mapColor(MapColor.COLOR_RED)
                    .strength(0.8F, 1.5F)
                    .sound(CarnisSoundTypes.organic())
                    .randomTicks())
    );

    public static final RegistryObject<Block> OSSIFIED_FLESH = BLOCKS.register(
            "ossified_flesh",
            () -> new FleshBlock(BlockBehaviour.Properties.of()
                    .mapColor(MapColor.SAND)
                    .strength(3.0F, 6.0F)
                    .sound(CarnisSoundTypes.organic())
                    .requiresCorrectToolForDrops()
                    .randomTicks())
    );

    public static final RegistryObject<Block> FIREPROOF_FLESH = BLOCKS.register(
            "fireproof_flesh",
            () -> new FleshBlock(BlockBehaviour.Properties.of()
                    .mapColor(MapColor.COLOR_BLACK)
                    .strength(4.0F, 12.0F)
                    .sound(CarnisSoundTypes.organic())
                    .requiresCorrectToolForDrops()
                    .randomTicks())
    );

    public static final RegistryObject<Block> PULSING_HEART = BLOCKS.register(
            "pulsing_heart",
            () -> new PulsingHeartBlock(BlockBehaviour.Properties.of()
                    .mapColor(MapColor.COLOR_RED)
                    .strength(2.5F, 6.0F)
                    .sound(CarnisSoundTypes.organic())
                    .lightLevel(state -> 3)
                    .noOcclusion())
    );

    public static final RegistryObject<Block> HIVE_EYE = BLOCKS.register(
            "hive_eye",
            () -> new HiveEyeBlock(BlockBehaviour.Properties.of()
                    .mapColor(MapColor.COLOR_RED)
                    .strength(1.6F, 3.0F)
                    .sound(CarnisSoundTypes.organic())
                    .noOcclusion())
    );


    public static final RegistryObject<Block> HIVE_MEMBRANE = BLOCKS.register("hive_membrane",
            () -> new HiveMembraneBlock(BlockBehaviour.Properties.copy(Blocks.RED_WOOL)
                    .strength(1.2F).sound(CarnisSoundTypes.membrane())));
    public static final RegistryObject<Block> SYNAPSE_NODE = BLOCKS.register("synapse_node",
            () -> new SynapseNodeBlock(BlockBehaviour.Properties.copy(Blocks.REDSTONE_LAMP)
                    .strength(1.5F).sound(CarnisSoundTypes.organic())
                    .lightLevel(state -> state.getValue(SynapseNodeBlock.POWER) > 0 ? 15 : 0)));
    public static final RegistryObject<Block> INCUBATION_CYST = BLOCKS.register("incubation_cyst",
            () -> new IncubationCystBlock(BlockBehaviour.Properties.copy(Blocks.NETHER_WART_BLOCK)
                    .strength(0.6F).noOcclusion().sound(CarnisSoundTypes.organic()).lightLevel(state -> 2)));
    public static final RegistryObject<Block> PURIFIER_LAMP = BLOCKS.register("purifier_lamp",
            () -> new PurifierLampBlock(BlockBehaviour.Properties.copy(Blocks.LANTERN)
                    .strength(1.5F).lightLevel(state -> 15).sound(net.minecraft.world.level.block.SoundType.LANTERN)));

    public static final RegistryObject<com.carnis.mod.fluid.GastricAcidBlock> GASTRIC_ACID = BLOCKS.register(
            "gastric_acid", () -> new com.carnis.mod.fluid.GastricAcidBlock(
                    BlockBehaviour.Properties.copy(Blocks.WATER).noLootTable()
                            .sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<Block> ACID_FLESH = BLOCKS.register(
            "acid_flesh", () -> new com.carnis.mod.block.AcidFleshBlock(
                    BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_GREEN)
                            .strength(2.5F, 5.0F).sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<Block> SPIRE_FLESH = BLOCKS.register(
            "spire_flesh", () -> new com.carnis.mod.block.SpireFleshBlock(
                    BlockBehaviour.Properties.of().mapColor(MapColor.QUARTZ)
                            .strength(2.5F, 5.0F).sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<Block> NERVE_DOME_SHELL = BLOCKS.register(
            "nerve_dome_shell", () -> new com.carnis.mod.block.NerveDomeShellBlock(
                    BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_PURPLE)
                            .strength(2.0F, 4.0F).sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<com.carnis.mod.block.AbyssalMawBlock> ABYSSAL_MAW = BLOCKS.register(
            "abyssal_maw", () -> new com.carnis.mod.block.AbyssalMawBlock(
                    BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_GREEN).noOcclusion()
                            .strength(1.5F, 3.5F).sound(CarnisSoundTypes.organic()).randomTicks()));

    public static final RegistryObject<com.carnis.mod.block.AllSeeingEyeBlock> ALL_SEEING_EYE = BLOCKS.register(
            "all_seeing_eye", () -> new com.carnis.mod.block.AllSeeingEyeBlock(
                    BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_RED).noOcclusion()
                            .strength(1.6F, 3.0F).sound(CarnisSoundTypes.organic()).randomTicks()));

    public static final RegistryObject<com.carnis.mod.block.SentinelSpireBlock> SENTINEL_SPIRE = BLOCKS.register(
            "sentinel_spire", () -> new com.carnis.mod.block.SentinelSpireBlock(
                    BlockBehaviour.Properties.of().mapColor(MapColor.QUARTZ).noOcclusion()
                            .strength(2.2F, 5.0F).sound(CarnisSoundTypes.organic()).randomTicks()
                            .lightLevel(state -> 4)));

    public static final RegistryObject<com.carnis.mod.block.NerveDomeCoreBlock> NERVE_DOME_CORE = BLOCKS.register(
            "nerve_dome_core", () -> new com.carnis.mod.block.NerveDomeCoreBlock(
                    BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_PURPLE).noOcclusion()
                            .strength(2.0F, 4.0F).sound(CarnisSoundTypes.organic()).randomTicks()));

    public static final RegistryObject<com.carnis.mod.block.ThornWhipBlock> THORN_WHIP = BLOCKS.register(
            "thorn_whip", () -> new com.carnis.mod.block.ThornWhipBlock(
                    BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_RED).noOcclusion()
                            .strength(1.0F, 2.0F).sound(CarnisSoundTypes.organic()).randomTicks()));

    public static final RegistryObject<com.carnis.mod.block.ThornWhipTipBlock> THORN_WHIP_TIP = BLOCKS.register(
            "thorn_whip_tip", () -> new com.carnis.mod.block.ThornWhipTipBlock(
                    BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_RED).noOcclusion()
                            .strength(1.0F, 2.0F).noLootTable().sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<com.carnis.mod.block.EyeRelayBlock> EYE_RELAY = BLOCKS.register(
            "eye_relay", () -> new com.carnis.mod.block.EyeRelayBlock(BlockBehaviour.Properties.of()
                    .mapColor(MapColor.COLOR_RED).strength(40.0F, 6.0F).requiresCorrectToolForDrops()
                    .noOcclusion().sound(CarnisSoundTypes.organic())));

    // --- «ИИ мутации личинок» (ТЗ 2026-11-30): четыре крупных структуры Улья ---

    public static final RegistryObject<com.carnis.mod.block.SynapticPylonBlock> SYNAPTIC_PYLON = BLOCKS.register(
            "synaptic_pylon", () -> new com.carnis.mod.block.SynapticPylonBlock(BlockBehaviour
                    .Properties.copy(Blocks.CRIMSON_STEM).mapColor(MapColor.COLOR_GREEN)
                    .strength(2.0F, 4.0F).noOcclusion().sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<com.carnis.mod.block.RibBarricadeBlock> RIB_BARRICADE = BLOCKS.register(
            "rib_barricade", () -> new com.carnis.mod.block.RibBarricadeBlock(BlockBehaviour
                    .Properties.copy(Blocks.NETHER_BRICK_FENCE).mapColor(MapColor.QUARTZ)
                    .strength(2.0F, 4.0F).noOcclusion().sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<com.carnis.mod.block.SporeTendrilsBlock> SPORE_TENDRILS = BLOCKS.register(
            "spore_tendrils", () -> new com.carnis.mod.block.SporeTendrilsBlock(BlockBehaviour
                    .Properties.copy(Blocks.WEEPING_VINES).noCollission().noOcclusion()
                    .randomTicks().sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<com.carnis.mod.block.SporeTendrilsPlantBlock> SPORE_TENDRILS_PLANT = BLOCKS.register(
            "spore_tendrils_plant", () -> new com.carnis.mod.block.SporeTendrilsPlantBlock(BlockBehaviour
                    .Properties.copy(Blocks.WEEPING_VINES_PLANT).noCollission().noOcclusion()
                    .sound(CarnisSoundTypes.organic())));


    // --- Set-dressing «Буферная зона» / заражённая поверхность (2026-12-01): 5 базовых блоков по списку владельца ---

    public static final RegistryObject<Block> CALCIFIED_STONE = BLOCKS.register("calcified_stone",
            () -> new com.carnis.mod.block.GlowCubeBlock(BlockBehaviour.Properties.copy(Blocks.DEEPSLATE)
                    .mapColor(MapColor.STONE).sound(SoundType.STONE)));

    public static final RegistryObject<Block> SPORE_MEMBRANE_LEAVES = BLOCKS.register("spore_membrane_leaves",
            () -> new com.carnis.mod.block.GlowLeavesBlock(BlockBehaviour.Properties.copy(Blocks.OAK_LEAVES)
                    .mapColor(MapColor.COLOR_PURPLE).sound(CarnisSoundTypes.organic())));

    public static final RegistryObject<Block> NECROTIC_LOG = BLOCKS.register("necrotic_log",
            () -> new com.carnis.mod.block.GlowLogBlock(BlockBehaviour.Properties.copy(Blocks.CRIMSON_STEM)
                    .mapColor(MapColor.COLOR_BLACK).strength(2.0F, 3.0F).sound(SoundType.WOOD)));

    public static final RegistryObject<Block> POROUS_BONE_BLOCK = BLOCKS.register("porous_bone_block",
            () -> new com.carnis.mod.block.GlowCubeBlock(BlockBehaviour.Properties.copy(Blocks.DEEPSLATE)
                    .mapColor(MapColor.QUARTZ).strength(1.5F, 3.0F)
                    .requiresCorrectToolForDrops().sound(SoundType.STONE)));

    public static final RegistryObject<Block> VEINED_SOIL = BLOCKS.register("veined_soil",
            () -> new com.carnis.mod.block.VeinedSoilBlock(BlockBehaviour.Properties.copy(Blocks.DIRT)
                    .mapColor(MapColor.DIRT).sound(SoundType.GRAVEL).randomTicks()));

    private ModBlocks() {
    }

    public static void register(IEventBus modEventBus) {
        BLOCKS.register(modEventBus);
    }
}
