package com.carnis.mod.init;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.FleshAmalgamEntity;
import com.carnis.mod.entity.InfectedZombieEntity;
import com.carnis.mod.entity.InfectedSkeletonEntity;
import com.carnis.mod.entity.InfectedCreeperEntity;
import com.carnis.mod.entity.InfectedSpiderEntity;

import com.carnis.mod.entity.ViralDartEntity;
import com.carnis.mod.entity.PurificationDartEntity;
import com.carnis.mod.entity.PustuleGrenadeEntity;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.MobCategory;
import net.minecraft.core.BlockPos;
import net.minecraft.tags.BlockTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.level.ServerLevelAccessor;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.entity.SpawnPlacements;
import net.minecraftforge.event.entity.SpawnPlacementRegisterEvent;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModEntities {
    public static final DeferredRegister<EntityType<?>> ENTITY_TYPES =
            DeferredRegister.create(ForgeRegistries.ENTITY_TYPES, CarnisMod.MOD_ID);

    public static final RegistryObject<EntityType<com.carnis.mod.entity.HiveSentinelEntity>> HIVE_SENTINEL = ENTITY_TYPES.register(
            "hive_sentinel", () -> EntityType.Builder.<com.carnis.mod.entity.HiveSentinelEntity>of(
                    com.carnis.mod.entity.HiveSentinelEntity::new, MobCategory.MONSTER)
                    .sized(0.9F, 1.8F).clientTrackingRange(8).build("carnis:hive_sentinel"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.CerebralNexusEntity>> CEREBRAL_NEXUS = ENTITY_TYPES.register(
            "cerebral_nexus", () -> EntityType.Builder.<com.carnis.mod.entity.CerebralNexusEntity>of(
                    com.carnis.mod.entity.CerebralNexusEntity::new, MobCategory.MONSTER)
                    .sized(1.3F, 2.2F).clientTrackingRange(10).build("carnis:cerebral_nexus"));

    public static final RegistryObject<EntityType<com.carnis.mod.entity.ParasiticTendrilEntity>> PARASITIC_TENDRIL = ENTITY_TYPES.register(
            "parasitic_tendril", () -> EntityType.Builder.<com.carnis.mod.entity.ParasiticTendrilEntity>of(
                    com.carnis.mod.entity.ParasiticTendrilEntity::new, MobCategory.MONSTER)
                    .sized(0.5F, 1.2F).clientTrackingRange(8).build("carnis:parasitic_tendril"));

    public static final RegistryObject<EntityType<com.carnis.mod.entity.BroodLarvaEntity>> BROOD_LARVA = ENTITY_TYPES.register(
            "brood_larva", () -> EntityType.Builder.<com.carnis.mod.entity.BroodLarvaEntity>of(
                    com.carnis.mod.entity.BroodLarvaEntity::new, MobCategory.MONSTER)
                    .sized(0.7F, 0.45F).clientTrackingRange(8).build("carnis:brood_larva"));

    public static final RegistryObject<EntityType<com.carnis.mod.entity.CarnisSkystalkerEntity>> SKYSTALKER = ENTITY_TYPES.register(
            "carnis_skystalker", () -> EntityType.Builder.<com.carnis.mod.entity.CarnisSkystalkerEntity>of(
                    com.carnis.mod.entity.CarnisSkystalkerEntity::new, MobCategory.MONSTER)
                    .sized(1.1F, 0.9F).clientTrackingRange(10).build("carnis:carnis_skystalker"));

    public static final RegistryObject<EntityType<com.carnis.mod.entity.BiomassMaggotEntity>> BIOMASS_MAGGOT =
            ENTITY_TYPES.register("biomass_maggot", () -> EntityType.Builder
                    .<com.carnis.mod.entity.BiomassMaggotEntity>of(com.carnis.mod.entity.BiomassMaggotEntity::new, MobCategory.MONSTER)
                    .sized(0.55F, 0.35F).clientTrackingRange(8).build("carnis:biomass_maggot"));

    public static final RegistryObject<EntityType<InfectedZombieEntity>> INFECTED_ZOMBIE = ENTITY_TYPES.register(
            "infected_zombie", () -> EntityType.Builder.<InfectedZombieEntity>of(InfectedZombieEntity::new, MobCategory.MONSTER)
                    .sized(0.6F, 1.95F).clientTrackingRange(8).build("carnis:infected_zombie"));

    public static final RegistryObject<EntityType<InfectedSkeletonEntity>> INFECTED_SKELETON = ENTITY_TYPES.register(
            "infected_skeleton", () -> EntityType.Builder.<InfectedSkeletonEntity>of(InfectedSkeletonEntity::new, MobCategory.MONSTER)
                    .sized(0.6F, 1.99F).clientTrackingRange(8).build("carnis:infected_skeleton"));
    public static final RegistryObject<EntityType<InfectedCreeperEntity>> INFECTED_CREEPER = ENTITY_TYPES.register(
            "infected_creeper", () -> EntityType.Builder.<InfectedCreeperEntity>of(InfectedCreeperEntity::new, MobCategory.MONSTER)
                    .sized(0.6F, 1.7F).clientTrackingRange(8).build("carnis:infected_creeper"));
    public static final RegistryObject<EntityType<InfectedSpiderEntity>> INFECTED_SPIDER = ENTITY_TYPES.register(
            "infected_spider", () -> EntityType.Builder.<InfectedSpiderEntity>of(InfectedSpiderEntity::new, MobCategory.MONSTER)
                    .sized(1.4F, 0.9F).clientTrackingRange(8).build("carnis:infected_spider"));

    public static final RegistryObject<EntityType<com.carnis.mod.entity.FleshSpatProjectileEntity>> FLESH_SPAT = ENTITY_TYPES.register(
            "flesh_spat", () -> EntityType.Builder.<com.carnis.mod.entity.FleshSpatProjectileEntity>of(
                    com.carnis.mod.entity.FleshSpatProjectileEntity::new, MobCategory.MISC)
                    .sized(0.25F, 0.25F).clientTrackingRange(4).updateInterval(1).build("carnis:flesh_spat"));

    public static final RegistryObject<EntityType<com.carnis.mod.entity.AmalgamBileProjectile>> AMALGAM_BILE = ENTITY_TYPES.register(
            "amalgam_bile", () -> EntityType.Builder.<com.carnis.mod.entity.AmalgamBileProjectile>of(
                    com.carnis.mod.entity.AmalgamBileProjectile::new, MobCategory.MISC)
                    .sized(0.25F, 0.25F).clientTrackingRange(8).updateInterval(1).build("carnis:amalgam_bile"));

    public static final RegistryObject<EntityType<com.carnis.mod.entity.HiveSporeCloudEntity>> HIVE_SPORE_CLOUD = ENTITY_TYPES.register(
            "hive_spore_cloud", () -> EntityType.Builder.<com.carnis.mod.entity.HiveSporeCloudEntity>of(
                    com.carnis.mod.entity.HiveSporeCloudEntity::new, MobCategory.MISC)
                    .sized(6F, 0.5F).clientTrackingRange(10).updateInterval(10).build("carnis:hive_spore_cloud"));

    public static final RegistryObject<EntityType<com.carnis.mod.entity.CarnisSporeBombEntity>> CARNIS_SPORE_BOMB = ENTITY_TYPES.register(
            "carnis_spore_bomb", () -> EntityType.Builder.<com.carnis.mod.entity.CarnisSporeBombEntity>of(
                    com.carnis.mod.entity.CarnisSporeBombEntity::new, MobCategory.MISC)
                    .sized(0.25F, 0.25F).clientTrackingRange(8).updateInterval(1).build("carnis:carnis_spore_bomb"));

    public static final RegistryObject<EntityType<com.carnis.mod.entity.projectile.InoculatorDartEntity>> INOCULATOR_DART = ENTITY_TYPES.register(
            "inoculator_dart", () -> EntityType.Builder.<com.carnis.mod.entity.projectile.InoculatorDartEntity>of(
                    com.carnis.mod.entity.projectile.InoculatorDartEntity::new, MobCategory.MISC)
                    .sized(0.5F, 0.5F).clientTrackingRange(8).updateInterval(1).build("carnis:inoculator_dart"));

    public static final RegistryObject<EntityType<ViralDartEntity>> VIRAL_DART = ENTITY_TYPES.register(
            "viral_dart", () -> EntityType.Builder.<ViralDartEntity>of(ViralDartEntity::new, MobCategory.MISC)
                    .sized(0.5F, 0.5F).clientTrackingRange(4).updateInterval(1).build("carnis:viral_dart"));
    public static final RegistryObject<EntityType<PurificationDartEntity>> PURIFICATION_DART = ENTITY_TYPES.register(
            "purification_dart", () -> EntityType.Builder.<PurificationDartEntity>of(PurificationDartEntity::new, MobCategory.MISC)
                    .sized(0.5F, 0.5F).clientTrackingRange(4).updateInterval(1).build("carnis:purification_dart"));


    public static final RegistryObject<EntityType<PustuleGrenadeEntity>> PUSTULE_GRENADE = ENTITY_TYPES.register(
            "pustule_grenade", () -> EntityType.Builder.<PustuleGrenadeEntity>of(
                    PustuleGrenadeEntity::new, MobCategory.MISC)
                    .sized(0.25F, 0.25F).clientTrackingRange(4).updateInterval(10)
                    .build("carnis:pustule_grenade"));

    public static final RegistryObject<EntityType<com.carnis.mod.entity.FleshbornEntity>>
            FLESHBORN = ENTITY_TYPES.register(
                    "fleshborn",
                    () -> EntityType.Builder.of(
                                    com.carnis.mod.entity.FleshbornEntity::new,
                                    MobCategory.MONSTER
                            )
                            .sized(0.7F, 1.8F)
                            .clientTrackingRange(8)
                            .build(new ResourceLocation(
                                    CarnisMod.MOD_ID,
                                    "fleshborn"
                            ).toString())
            );

    public static final RegistryObject<EntityType<FleshAmalgamEntity>>
            FLESH_AMALGAM = ENTITY_TYPES.register(
                    "flesh_amalgam",
                    () -> EntityType.Builder.of(
                                    FleshAmalgamEntity::new,
                                    MobCategory.MONSTER
                            )
                            .sized(1.4F, 2.75F)
                            .clientTrackingRange(10)
                            .updateInterval(3)
                            .build(new ResourceLocation(
                                    CarnisMod.MOD_ID,
                                    "flesh_amalgam"
                            ).toString())
            );

    // ===== Вторая волна заражённых (4.2.0) =====
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedEndermanEntity>> INFECTED_ENDERMAN = ENTITY_TYPES.register(
            "infected_enderman", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedEndermanEntity>of(
                            com.carnis.mod.entity.InfectedEndermanEntity::new, MobCategory.MONSTER)
                    .sized(0.6F, 3.04F).clientTrackingRange(8).build("carnis:infected_enderman"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedEndermanBEntity>> INFECTED_ENDERMAN_B = ENTITY_TYPES.register(
            "infected_enderman_b", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedEndermanBEntity>of(
                            com.carnis.mod.entity.InfectedEndermanBEntity::new, MobCategory.MONSTER)
                    .sized(0.6F, 3.17F).clientTrackingRange(8).build("carnis:infected_enderman_b"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedSlimeEntity>> INFECTED_SLIME = ENTITY_TYPES.register(
            "infected_slime", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedSlimeEntity>of(
                            com.carnis.mod.entity.InfectedSlimeEntity::new, MobCategory.MONSTER)
                    .sized(2.08F, 2.08F).clientTrackingRange(8).build("carnis:infected_slime"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedSlimeBEntity>> INFECTED_SLIME_B = ENTITY_TYPES.register(
            "infected_slime_b", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedSlimeBEntity>of(
                            com.carnis.mod.entity.InfectedSlimeBEntity::new, MobCategory.MONSTER)
                    .sized(2.08F, 2.08F).clientTrackingRange(8).build("carnis:infected_slime_b"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedVindicatorEntity>> INFECTED_VINDICATOR = ENTITY_TYPES.register(
            "infected_vindicator", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedVindicatorEntity>of(
                            com.carnis.mod.entity.InfectedVindicatorEntity::new, MobCategory.MONSTER)
                    .sized(0.6F, 2.24F).clientTrackingRange(8).build("carnis:infected_vindicator"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedVindicatorBEntity>> INFECTED_VINDICATOR_B = ENTITY_TYPES.register(
            "infected_vindicator_b", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedVindicatorBEntity>of(
                            com.carnis.mod.entity.InfectedVindicatorBEntity::new, MobCategory.MONSTER)
                    .sized(0.6F, 2.31F).clientTrackingRange(8).build("carnis:infected_vindicator_b"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedPillagerEntity>> INFECTED_PILLAGER = ENTITY_TYPES.register(
            "infected_pillager", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedPillagerEntity>of(
                            com.carnis.mod.entity.InfectedPillagerEntity::new, MobCategory.MONSTER)
                    .sized(0.6F, 2.12F).clientTrackingRange(8).build("carnis:infected_pillager"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedPillagerBEntity>> INFECTED_PILLAGER_B = ENTITY_TYPES.register(
            "infected_pillager_b", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedPillagerBEntity>of(
                            com.carnis.mod.entity.InfectedPillagerBEntity::new, MobCategory.MONSTER)
                    .sized(0.6F, 2.25F).clientTrackingRange(8).build("carnis:infected_pillager_b"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedWitchEntity>> INFECTED_WITCH = ENTITY_TYPES.register(
            "infected_witch", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedWitchEntity>of(
                            com.carnis.mod.entity.InfectedWitchEntity::new, MobCategory.MONSTER)
                    .sized(0.6F, 2.75F).clientTrackingRange(8).build("carnis:infected_witch"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedWitchBEntity>> INFECTED_WITCH_B = ENTITY_TYPES.register(
            "infected_witch_b", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedWitchBEntity>of(
                            com.carnis.mod.entity.InfectedWitchBEntity::new, MobCategory.MONSTER)
                    .sized(0.6F, 2.75F).clientTrackingRange(8).build("carnis:infected_witch_b"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedEvokerEntity>> INFECTED_EVOKER = ENTITY_TYPES.register(
            "infected_evoker", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedEvokerEntity>of(
                            com.carnis.mod.entity.InfectedEvokerEntity::new, MobCategory.MONSTER)
                    .sized(0.6F, 2.74F).clientTrackingRange(8).build("carnis:infected_evoker"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedEvokerBEntity>> INFECTED_EVOKER_B = ENTITY_TYPES.register(
            "infected_evoker_b", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedEvokerBEntity>of(
                            com.carnis.mod.entity.InfectedEvokerBEntity::new, MobCategory.MONSTER)
                    .sized(0.6F, 2.21F).clientTrackingRange(8).build("carnis:infected_evoker_b"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedRavagerEntity>> INFECTED_RAVAGER = ENTITY_TYPES.register(
            "infected_ravager", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedRavagerEntity>of(
                            com.carnis.mod.entity.InfectedRavagerEntity::new, MobCategory.MONSTER)
                    .sized(1.95F, 2.73F).clientTrackingRange(10).build("carnis:infected_ravager"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.InfectedRavagerBEntity>> INFECTED_RAVAGER_B = ENTITY_TYPES.register(
            "infected_ravager_b", () -> EntityType.Builder.<com.carnis.mod.entity.InfectedRavagerBEntity>of(
                            com.carnis.mod.entity.InfectedRavagerBEntity::new, MobCategory.MONSTER)
                    .sized(1.95F, 3.25F).clientTrackingRange(10).build("carnis:infected_ravager_b"));

    public static final RegistryObject<EntityType<com.carnis.mod.entity.BoneNeedleProjectile>> BONE_NEEDLE = ENTITY_TYPES.register(
            "bone_needle", () -> EntityType.Builder.<com.carnis.mod.entity.BoneNeedleProjectile>of(
                            com.carnis.mod.entity.BoneNeedleProjectile::new, MobCategory.MISC)
                    .sized(0.15F, 0.15F).clientTrackingRange(4).updateInterval(10).build("carnis:bone_needle"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.AcidLobProjectile>> ACID_LOB = ENTITY_TYPES.register(
            "acid_lob", () -> EntityType.Builder.<com.carnis.mod.entity.AcidLobProjectile>of(
                            com.carnis.mod.entity.AcidLobProjectile::new, MobCategory.MISC)
                    .sized(0.3F, 0.3F).clientTrackingRange(4).updateInterval(10).build("carnis:acid_lob"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.SporePelletEntity>> SPORE_PELLET = ENTITY_TYPES.register(
            "spore_pellet", () -> EntityType.Builder.<com.carnis.mod.entity.SporePelletEntity>of(
                            com.carnis.mod.entity.SporePelletEntity::new, MobCategory.MISC)
                    .sized(0.15F, 0.15F).clientTrackingRange(4).updateInterval(2).build("carnis:spore_pellet"));
    public static final RegistryObject<EntityType<com.carnis.mod.entity.AcidPuddleEntity>> ACID_PUDDLE = ENTITY_TYPES.register(
            "acid_puddle", () -> EntityType.Builder.<com.carnis.mod.entity.AcidPuddleEntity>of(
                            com.carnis.mod.entity.AcidPuddleEntity::new, MobCategory.MISC)
                    .sized(4.0F, 0.5F).clientTrackingRange(8).updateInterval(10).build("carnis:acid_puddle"));

    /** Register this method from the existing MOD-bus ModEntityEvents subscriber. */
    public static void registerSpawnPlacements(SpawnPlacementRegisterEvent event) {
        event.register(PARASITIC_TENDRIL.get(), SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, ModEntities::canSpawnTendril,
                SpawnPlacementRegisterEvent.Operation.REPLACE);
        event.register(INFECTED_ZOMBIE.get(), SpawnPlacements.Type.ON_GROUND,
                Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, ModEntities::canSpawnInfectedZombie,
                SpawnPlacementRegisterEvent.Operation.REPLACE);
    }

    public static boolean canSpawnTendril(
            EntityType<com.carnis.mod.entity.ParasiticTendrilEntity> type,
            ServerLevelAccessor level, MobSpawnType reason, BlockPos pos, RandomSource random) {
        long dayTime = Math.floorMod(level.getLevel().getDayTime(), 24000L);
        return dayTime >= 13000L && dayTime < 23000L
                && level.getMaxLocalRawBrightness(pos) <= 7
                && level.getBlockState(pos.below()).is(BlockTags.ANIMALS_SPAWNABLE_ON);
    }

    public static boolean canSpawnInfectedZombie(
            EntityType<com.carnis.mod.entity.InfectedZombieEntity> type,
            ServerLevelAccessor level, MobSpawnType reason, BlockPos pos, RandomSource random) {
        if (level.getMaxLocalRawBrightness(pos) > 7) return false;
        if (!level.getBlockState(pos.below()).isSolidRender(level, pos.below())) return false;
        return com.carnis.mod.event.ChunkInfectionEvents.infectedChunk(
                level.getLevel(), new net.minecraft.world.level.ChunkPos(pos));
    }

    private ModEntities() {
    }

    public static void register(IEventBus modEventBus) {
        ENTITY_TYPES.register(modEventBus);
    }
}
