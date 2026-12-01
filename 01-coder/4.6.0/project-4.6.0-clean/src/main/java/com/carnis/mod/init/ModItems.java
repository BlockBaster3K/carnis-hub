package com.carnis.mod.init;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.item.BioPurifierItem;
import com.carnis.mod.item.NeuroResonatorArmorItem;
import net.minecraft.world.item.ArmorItem;
import com.carnis.mod.item.PneumaticInoculatorItem;
import com.carnis.mod.item.NeuroResonatorHelmetItem;
import com.carnis.mod.item.PurificationSerumItem;
import com.carnis.mod.item.SinewShieldItem;
import com.carnis.mod.item.PustuleGrenadeItem;
import com.carnis.mod.item.PurificationVialItem;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.Rarity;
import net.minecraftforge.common.ForgeSpawnEggItem;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModItems {
    public static final DeferredRegister<Item> ITEMS =
            DeferredRegister.create(ForgeRegistries.ITEMS, CarnisMod.MOD_ID);

    public static final RegistryObject<Item> BIOMASS_REMAINS = ITEMS.register("biomass_remains",
            () -> new BlockItem(ModBlocks.BIOMASS_REMAINS.get(), new Item.Properties()));

    public static final RegistryObject<Item> FLESH_BULB = ITEMS.register("flesh_bulb",
            () -> new com.carnis.mod.item.OrganicTooltipBlockItem(ModBlocks.FLESH_BULB.get(), new Item.Properties(), "flesh_bulb"));
    public static final RegistryObject<Item> SINEW_SPIKES = ITEMS.register("sinew_spikes",
            () -> new com.carnis.mod.item.OrganicTooltipBlockItem(ModBlocks.SINEW_SPIKES.get(), new Item.Properties(), "sinew_spikes"));
    public static final RegistryObject<ForgeSpawnEggItem> PARASITIC_TENDRIL_SPAWN_EGG = ITEMS.register(
            "parasitic_tendril_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.PARASITIC_TENDRIL,
                    0xFFFFFF, 0xd8a178, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> SKYSTALKER_SPAWN_EGG = ITEMS.register(
            "skystalker_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.SKYSTALKER,
                    0x6E3A2E, 0x00FFFF, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> HIVE_SENTINEL_SPAWN_EGG = ITEMS.register(

            "hive_sentinel_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.HIVE_SENTINEL,
                    0xFFFFFF, 0x99ca75, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> CEREBRAL_NEXUS_SPAWN_EGG = ITEMS.register(
            "cerebral_nexus_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.CEREBRAL_NEXUS,
                    0xFFFFFF, 0xd78c7b, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> BIOMASS_MAGGOT_SPAWN_EGG = ITEMS.register(
            "biomass_maggot_spawn_egg", () -> new com.carnis.mod.item.MaggotSpawnEggItem(ModEntities.BIOMASS_MAGGOT,
                    0x60202c, 0xc99d79, new Item.Properties()));

    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_ZOMBIE_SPAWN_EGG = ITEMS.register(
            "infected_zombie_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_ZOMBIE,
                    0x552d31, 0x8c9c54, new Item.Properties()));

    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_SKELETON_SPAWN_EGG = ITEMS.register(
            "infected_skeleton_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_SKELETON, 0x552d31, 0xc7b9a6, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_CREEPER_SPAWN_EGG = ITEMS.register(
            "infected_creeper_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_CREEPER, 0x552d31, 0x668b45, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_SPIDER_SPAWN_EGG = ITEMS.register(
            "infected_spider_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_SPIDER, 0x552d31, 0x654643, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_ENDERMAN_SPAWN_EGG = ITEMS.register(
            "infected_enderman_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_ENDERMAN, 0x33241F, 0xFF5C39, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_ENDERMAN_B_SPAWN_EGG = ITEMS.register(
            "infected_enderman_b_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_ENDERMAN_B, 0x241A30, 0x5FE0D8, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_SLIME_SPAWN_EGG = ITEMS.register(
            "infected_slime_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_SLIME, 0x3E5B2E, 0x8BD25A, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_SLIME_B_SPAWN_EGG = ITEMS.register(
            "infected_slime_b_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_SLIME_B, 0x4A3A1E, 0xC7D23F, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_VINDICATOR_SPAWN_EGG = ITEMS.register(
            "infected_vindicator_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_VINDICATOR, 0x3B2F2F, 0xD8CBB0, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_VINDICATOR_B_SPAWN_EGG = ITEMS.register(
            "infected_vindicator_b_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_VINDICATOR_B, 0x33241F, 0xFF8C5A, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_PILLAGER_SPAWN_EGG = ITEMS.register(
            "infected_pillager_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_PILLAGER, 0x333B2E, 0xC7B98A, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_PILLAGER_B_SPAWN_EGG = ITEMS.register(
            "infected_pillager_b_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_PILLAGER_B, 0x2E3A2E, 0xB7D957, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_WITCH_SPAWN_EGG = ITEMS.register(
            "infected_witch_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_WITCH, 0x2F3324, 0x8BD25A, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_WITCH_B_SPAWN_EGG = ITEMS.register(
            "infected_witch_b_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_WITCH_B, 0x3A2E1E, 0xD96B2F, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_EVOKER_SPAWN_EGG = ITEMS.register(
            "infected_evoker_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_EVOKER, 0x2E2A3F, 0x9A7BD0, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_EVOKER_B_SPAWN_EGG = ITEMS.register(
            "infected_evoker_b_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_EVOKER_B, 0x241F33, 0x5FE0D8, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_RAVAGER_SPAWN_EGG = ITEMS.register(
            "infected_ravager_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_RAVAGER, 0x402020, 0xFF5C39, new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> INFECTED_RAVAGER_B_SPAWN_EGG = ITEMS.register(
            "infected_ravager_b_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.INFECTED_RAVAGER_B, 0x33241A, 0xD9A03F, new Item.Properties()));

    public static final RegistryObject<net.minecraft.world.item.BucketItem> TAINTED_SLUDGE_BUCKET = ITEMS.register(
            "tainted_sludge_bucket", () -> new net.minecraft.world.item.BucketItem(ModFluids.SLUDGE_SOURCE,
                    new Item.Properties().craftRemainder(Items.BUCKET).stacksTo(1)));
    public static final RegistryObject<net.minecraft.world.item.BucketItem> GASTRIC_ACID_BUCKET = ITEMS.register(
            "gastric_acid_bucket", () -> new net.minecraft.world.item.BucketItem(ModFluids.GASTRIC_ACID_SOURCE,
                    new Item.Properties().craftRemainder(Items.BUCKET).stacksTo(1)));
    public static final RegistryObject<Item> ACID_FLESH = ITEMS.register("acid_flesh",
            () -> new BlockItem(ModBlocks.ACID_FLESH.get(), new Item.Properties()));
    public static final RegistryObject<Item> SPIRE_FLESH = ITEMS.register("spire_flesh",
            () -> new BlockItem(ModBlocks.SPIRE_FLESH.get(), new Item.Properties()));
    public static final RegistryObject<Item> NERVE_DOME_SHELL = ITEMS.register("nerve_dome_shell",
            () -> new BlockItem(ModBlocks.NERVE_DOME_SHELL.get(), new Item.Properties()));
    public static final RegistryObject<Item> ABYSSAL_MAW = ITEMS.register("abyssal_maw",
            () -> new com.carnis.mod.item.OrganBlockItem(ModBlocks.ABYSSAL_MAW.get(), new Item.Properties()));
    public static final RegistryObject<Item> ALL_SEEING_EYE = ITEMS.register("all_seeing_eye",
            () -> new com.carnis.mod.item.OrganBlockItem(ModBlocks.ALL_SEEING_EYE.get(), new Item.Properties()));
    public static final RegistryObject<Item> SENTINEL_SPIRE = ITEMS.register("sentinel_spire",
            () -> new com.carnis.mod.item.OrganBlockItem(ModBlocks.SENTINEL_SPIRE.get(), new Item.Properties()));
    public static final RegistryObject<Item> NERVE_DOME_CORE = ITEMS.register("nerve_dome_core",
            () -> new com.carnis.mod.item.OrganBlockItem(ModBlocks.NERVE_DOME_CORE.get(), new Item.Properties()));
    public static final RegistryObject<Item> THORN_WHIP = ITEMS.register("thorn_whip",
            () -> new com.carnis.mod.item.OrganBlockItem(ModBlocks.THORN_WHIP.get(), new Item.Properties()));
    public static final RegistryObject<ForgeSpawnEggItem> BROOD_LARVA_SPAWN_EGG = ITEMS.register(
            "brood_larva_spawn_egg", () -> new ForgeSpawnEggItem(ModEntities.BROOD_LARVA,
                    0x39461f, 0x8fe04f, new Item.Properties()));
    public static final RegistryObject<com.carnis.mod.item.CodexCarnisItem> RESEARCH_JOURNAL = ITEMS.register(
            "research_journal", () -> new com.carnis.mod.item.CodexCarnisItem(new Item.Properties()));
    public static final RegistryObject<Item> AMALGAM_BILE_GLOB = ITEMS.register("amalgam_bile_glob", () -> new Item(new Item.Properties()));
    public static final RegistryObject<Item> FLESH_SPAT = ITEMS.register("flesh_spat", () -> new Item(new Item.Properties()));
    public static final RegistryObject<Item> BONE_SCYTHE_ARM = ITEMS.register("bone_scythe_arm",
            () -> new Item(new Item.Properties().stacksTo(1)));

    public static final RegistryObject<Item> FLESH_VEINS = ITEMS.register("flesh_veins",
            () -> new BlockItem(ModBlocks.FLESH_VEINS.get(), new Item.Properties()));

    public static final RegistryObject<com.carnis.mod.item.AntibioticsItem> ANTIBIOTICS = ITEMS.register("antibiotics",
            () -> new com.carnis.mod.item.AntibioticsItem(new Item.Properties().stacksTo(16)));

    public static final RegistryObject<Item> NEURAL_BINDING_MATRIX = ITEMS.register(
            "neural_binding_matrix", () -> new Item(new Item.Properties()));
    public static final RegistryObject<NeuroResonatorArmorItem> NEURO_RESONATOR_CHESTPLATE = ITEMS.register(
            "neuro_resonator_chestplate", () -> new NeuroResonatorArmorItem(ArmorItem.Type.CHESTPLATE, new Item.Properties()));
    public static final RegistryObject<NeuroResonatorArmorItem> NEURO_RESONATOR_LEGGINGS = ITEMS.register(
            "neuro_resonator_leggings", () -> new NeuroResonatorArmorItem(ArmorItem.Type.LEGGINGS, new Item.Properties()));
    public static final RegistryObject<NeuroResonatorArmorItem> NEURO_RESONATOR_BOOTS = ITEMS.register(
            "neuro_resonator_boots", () -> new NeuroResonatorArmorItem(ArmorItem.Type.BOOTS, new Item.Properties()));

    public static final RegistryObject<Item> NERVE_PILLAR = ITEMS.register("nerve_pillar",
            () -> new com.carnis.mod.item.NervePillarItem(ModBlocks.NERVE_PILLAR.get(), new Item.Properties()));
    public static final RegistryObject<Item> VIRAL_DART = ITEMS.register("viral_dart",
            () -> new com.carnis.mod.item.ViralDartItem(new Item.Properties().stacksTo(64)));
    public static final RegistryObject<Item> PURIFICATION_DART = ITEMS.register("purification_dart",
            () -> new com.carnis.mod.item.PurificationDartItem(new Item.Properties().stacksTo(64)));
    public static final RegistryObject<PneumaticInoculatorItem> PNEUMATIC_INOCULATOR = ITEMS.register(
            "pneumatic_inoculator", () -> new PneumaticInoculatorItem(new Item.Properties().stacksTo(1)));

    public static final RegistryObject<Item> CREEPING_TENDRILS = ITEMS.register(
            "creeping_tendrils", () -> new BlockItem(ModBlocks.CREEPING_TENDRILS.get(), new Item.Properties()));
    public static final RegistryObject<Item> PUSTULE_CLUSTER = ITEMS.register(
            "pustule_cluster", () -> new com.carnis.mod.item.OrganBlockItem(ModBlocks.PUSTULE_CLUSTER.get(), new Item.Properties()));
    public static final RegistryObject<Item> STOMACH_POOL = ITEMS.register(
            "stomach_pool", () -> new com.carnis.mod.item.OrganBlockItem(ModBlocks.STOMACH_POOL.get(), new Item.Properties()));

    public static final RegistryObject<Item> SPORE_SPROUT = ITEMS.register(
            "spore_sprout", () -> new BlockItem(ModBlocks.SPORE_SPROUT.get(), new Item.Properties()));

    public static final RegistryObject<Item> SPORE_BLOOMER = ITEMS.register(
            "spore_bloomer", () -> new BlockItem(ModBlocks.SPORE_BLOOMER.get(), new Item.Properties()));
    public static final RegistryObject<Item> CARNIS_WEB = ITEMS.register(
            "carnis_web", () -> new BlockItem(ModBlocks.CARNIS_WEB.get(), new Item.Properties()));
    public static final RegistryObject<Item> CARNIS_SPORE = ITEMS.register(
            "carnis_spore", () -> new Item(new Item.Properties().stacksTo(16)));
    public static final RegistryObject<Item> NEURAL_MOSS = ITEMS.register(
            "neural_moss", () -> new com.carnis.mod.item.OrganicTooltipBlockItem(ModBlocks.NEURAL_MOSS.get(), new Item.Properties(), "neural_moss"));

    public static final RegistryObject<Item> CHARRED_FLESH = ITEMS.register(
            "charred_flesh",
            () -> new BlockItem(ModBlocks.CHARRED_FLESH.get(), new Item.Properties())
    );

    public static final RegistryObject<Item> LIVING_FLESH = ITEMS.register(
            "living_flesh",
            () -> new BlockItem(ModBlocks.LIVING_FLESH.get(), new Item.Properties())
    );

    public static final RegistryObject<Item> OSSIFIED_FLESH = ITEMS.register(
            "ossified_flesh",
            () -> new BlockItem(ModBlocks.OSSIFIED_FLESH.get(), new Item.Properties())
    );

    public static final RegistryObject<Item> FIREPROOF_FLESH = ITEMS.register(
            "fireproof_flesh",
            () -> new BlockItem(ModBlocks.FIREPROOF_FLESH.get(), new Item.Properties())
    );

    public static final RegistryObject<Item> PULSING_HEART = ITEMS.register(
            "pulsing_heart",
            () -> new com.carnis.mod.item.PulsingHeartItem(
                    ModBlocks.PULSING_HEART.get(),
                    new Item.Properties()
            )
    );

    public static final RegistryObject<Item> HIVE_EYE = ITEMS.register(
            "hive_eye",
            () -> new com.carnis.mod.item.HiveEyeItem(
                    ModBlocks.HIVE_EYE.get(),
                    new Item.Properties()
            )
    );


    public static final RegistryObject<Item> HIVE_MEMBRANE = ITEMS.register("hive_membrane",
            () -> new com.carnis.mod.item.OrganicTooltipBlockItem(ModBlocks.HIVE_MEMBRANE.get(), new Item.Properties(), "hive_membrane"));
    public static final RegistryObject<Item> SYNAPSE_NODE = ITEMS.register("synapse_node",
            () -> new com.carnis.mod.item.OrganicTooltipBlockItem(ModBlocks.SYNAPSE_NODE.get(), new Item.Properties(), "synapse_node"));
    public static final RegistryObject<Item> INCUBATION_CYST = ITEMS.register("incubation_cyst",
            () -> new com.carnis.mod.item.OrganicTooltipBlockItem(ModBlocks.INCUBATION_CYST.get(), new Item.Properties(), "incubation_cyst"));
    public static final RegistryObject<Item> PURIFIER_LAMP = ITEMS.register("purifier_lamp",
            () -> new com.carnis.mod.item.OrganicTooltipBlockItem(ModBlocks.PURIFIER_LAMP.get(), new Item.Properties(), "purifier_lamp"));
    public static final RegistryObject<Item> SINEW_SHIELD = ITEMS.register("sinew_shield",
            () -> new SinewShieldItem(new Item.Properties().durability(336)));
    public static final RegistryObject<Item> BONE_SCYTHE = ITEMS.register("bone_scythe",
            () -> new com.carnis.mod.item.BoneScytheItem(new Item.Properties().durability(180)));
    public static final RegistryObject<Item> OSSIFIED_SCYTHE = ITEMS.register("ossified_scythe",
            () -> new com.carnis.mod.item.OssifiedScytheItem(new Item.Properties().durability(650)));
    public static final RegistryObject<Item> PUSTULE_GRENADE = ITEMS.register("pustule_grenade",
            () -> new PustuleGrenadeItem(new Item.Properties().stacksTo(16)));
    public static final RegistryObject<Item> PURIFICATION_VIAL = ITEMS.register("purification_vial",
            () -> new PurificationVialItem(new Item.Properties().stacksTo(16)));

    public static final RegistryObject<ForgeSpawnEggItem>
            FLESHBORN_SPAWN_EGG = ITEMS.register(
                    "fleshborn_spawn_egg",
                    () -> new ForgeSpawnEggItem(
                            ModEntities.FLESHBORN,
                            0x4A0E18,
                            0xD98B76,
                            new Item.Properties()
                    )
            );

    public static final RegistryObject<ForgeSpawnEggItem>
            FLESH_AMALGAM_SPAWN_EGG = ITEMS.register(
                    "flesh_amalgam_spawn_egg",
                    () -> new ForgeSpawnEggItem(
                            ModEntities.FLESH_AMALGAM,
                            0x6F1B31,
                            0xD98B76,
                            new Item.Properties()
                    )
            );

    public static final RegistryObject<PurificationSerumItem>
            PURIFICATION_SERUM = ITEMS.register(
                    "purification_serum",
                    () -> new PurificationSerumItem(
                            new Item.Properties()
                                    .stacksTo(16)
                                    .craftRemainder(Items.GLASS_BOTTLE)
                                    .rarity(Rarity.UNCOMMON)
                    )
            );

    public static final RegistryObject<BioPurifierItem>
            BIO_PURIFIER = ITEMS.register(
                    "bio_purifier",
                    () -> new BioPurifierItem(
                            new Item.Properties()
                                    .durability(BioPurifierItem.MAX_DURABILITY)
                                    .rarity(Rarity.RARE)
                    )
            );

    public static final RegistryObject<NeuroResonatorHelmetItem>
            NEURO_RESONATOR_HELMET = ITEMS.register(
                    "neuro_resonator_helmet",
                    () -> new NeuroResonatorHelmetItem(
                            new Item.Properties()
                                    .rarity(Rarity.UNCOMMON)
                    )
            );

    public static final RegistryObject<com.carnis.mod.item.armor.FleshboundArmorItem> FLESHBOUND_HELMET =
            ITEMS.register("fleshbound_helmet",
                    () -> new com.carnis.mod.item.armor.FleshboundArmorItem(
                            ArmorItem.Type.HELMET, new Item.Properties().rarity(Rarity.RARE)));
    public static final RegistryObject<com.carnis.mod.item.armor.FleshboundArmorItem> FLESHBOUND_CHESTPLATE =
            ITEMS.register("fleshbound_chestplate",
                    () -> new com.carnis.mod.item.armor.FleshboundArmorItem(
                            ArmorItem.Type.CHESTPLATE, new Item.Properties().rarity(Rarity.RARE)));
    public static final RegistryObject<com.carnis.mod.item.armor.FleshboundArmorItem> FLESHBOUND_LEGGINGS =
            ITEMS.register("fleshbound_leggings",
                    () -> new com.carnis.mod.item.armor.FleshboundArmorItem(
                            ArmorItem.Type.LEGGINGS, new Item.Properties().rarity(Rarity.RARE)));
    public static final RegistryObject<com.carnis.mod.item.armor.FleshboundArmorItem> FLESHBOUND_BOOTS =
            ITEMS.register("fleshbound_boots",
                    () -> new com.carnis.mod.item.armor.FleshboundArmorItem(
                            ArmorItem.Type.BOOTS, new Item.Properties().rarity(Rarity.RARE)));

    public static final RegistryObject<com.carnis.mod.item.RespiratorItem> RESPIRATOR = ITEMS.register(
            "respirator", () -> new com.carnis.mod.item.RespiratorItem(
                    new Item.Properties().stacksTo(1).rarity(Rarity.UNCOMMON)));
    public static final RegistryObject<com.carnis.mod.item.NeuroHelmetItem> NEURO_HELMET = ITEMS.register(
            "neuro_helmet", () -> new com.carnis.mod.item.NeuroHelmetItem(
                    new Item.Properties().stacksTo(1).rarity(Rarity.UNCOMMON)));
    public static final RegistryObject<com.carnis.mod.item.FlameTankItem> FLAME_TANK = ITEMS.register(
            "flame_tank", () -> new com.carnis.mod.item.FlameTankItem(
                    new Item.Properties().stacksTo(1).rarity(Rarity.RARE)));

    // --- «ИИ мутации личинок» (ТЗ 2026-11-30) ---
    public static final RegistryObject<Item> SYNAPTIC_PYLON = ITEMS.register(
            "synaptic_pylon", () -> new BlockItem(ModBlocks.SYNAPTIC_PYLON.get(), new Item.Properties()));
    public static final RegistryObject<Item> INCUBATION_CRUCIBLE = ITEMS.register(
            "incubation_crucible", () -> new BlockItem(ModBlocks.INCUBATION_CRUCIBLE.get(), new Item.Properties()));
    public static final RegistryObject<Item> RIB_BARRICADE = ITEMS.register(
            "rib_barricade", () -> new BlockItem(ModBlocks.RIB_BARRICADE.get(), new Item.Properties()));
    public static final RegistryObject<Item> SPORE_TENDRILS = ITEMS.register(
            "spore_tendrils", () -> new BlockItem(ModBlocks.SPORE_TENDRILS.get(), new Item.Properties()));


    // --- Set-dressing «Буферная зона» (2026-12-01): 5 базовых блоков по списку владельца ---
    public static final RegistryObject<Item> CALCIFIED_STONE = ITEMS.register(
            "calcified_stone", () -> new BlockItem(ModBlocks.CALCIFIED_STONE.get(), new Item.Properties()));
    public static final RegistryObject<Item> SPORE_MEMBRANE_LEAVES = ITEMS.register(
            "spore_membrane_leaves", () -> new BlockItem(ModBlocks.SPORE_MEMBRANE_LEAVES.get(), new Item.Properties()));
    public static final RegistryObject<Item> NECROTIC_LOG = ITEMS.register(
            "necrotic_log", () -> new BlockItem(ModBlocks.NECROTIC_LOG.get(), new Item.Properties()));
    public static final RegistryObject<Item> POROUS_BONE_BLOCK = ITEMS.register(
            "porous_bone_block", () -> new BlockItem(ModBlocks.POROUS_BONE_BLOCK.get(), new Item.Properties()));
    public static final RegistryObject<Item> VEINED_SOIL = ITEMS.register(
            "veined_soil", () -> new BlockItem(ModBlocks.VEINED_SOIL.get(), new Item.Properties()));

    private ModItems() {
    }

    public static void register(IEventBus modEventBus) {
        ITEMS.register(modEventBus);
    }
}
