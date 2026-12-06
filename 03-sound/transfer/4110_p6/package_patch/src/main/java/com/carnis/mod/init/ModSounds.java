package com.carnis.mod.init;

import com.carnis.mod.CarnisMod;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

public final class ModSounds {
    public static final DeferredRegister<SoundEvent> SOUND_EVENTS =
            DeferredRegister.create(ForgeRegistries.SOUND_EVENTS, CarnisMod.MOD_ID);

    public static final RegistryObject<SoundEvent> INOCULATOR_FIRE =
            registerVariableRangeSound("item.inoculator.fire");
    public static final RegistryObject<SoundEvent> DART_HIT =
            registerVariableRangeSound("entity.dart.hit");

    public static final RegistryObject<SoundEvent> PURIFIER_IGNITE = registerVariableRangeSound("item.purifier.ignite");
    public static final RegistryObject<SoundEvent> PURIFIER_LOOP = registerVariableRangeSound("item.purifier.loop");
    public static final RegistryObject<SoundEvent> FLAMETHROWER_FIRE = registerVariableRangeSound("flamethrower_fire");
    public static final RegistryObject<SoundEvent> AMALGAM_SMASH = registerVariableRangeSound("amalgam_smash");
    public static final RegistryObject<SoundEvent> ORGANIC_CREAK = registerVariableRangeSound("organic_creak");
    public static final RegistryObject<SoundEvent> AMALGAM_ROAR = registerVariableRangeSound("amalgam_roar");

    public static final RegistryObject<SoundEvent> HEARTBEAT_LOOP = registerVariableRangeSound("heartbeat_loop");
    public static final RegistryObject<SoundEvent> HIVE_HEARTBEAT = registerVariableRangeSound("hive.heartbeat");

    public static final RegistryObject<SoundEvent> AMALGAM_STEP = registerVariableRangeSound("amalgam_step");

    public static final RegistryObject<SoundEvent> PHANTOM_CREEPER =
            registerVariableRangeSound("phantom_creeper");

    public static final RegistryObject<SoundEvent> PHANTOM_FOOTSTEPS =
            registerVariableRangeSound("phantom_footsteps");

    public static final RegistryObject<SoundEvent> PHANTOM_WHISPER =
            registerVariableRangeSound("phantom_whisper");

    // Пакет 6 «Игрок»: сердцебиение игрока и стингеры стадий заражения (не позиционные)
    public static final RegistryObject<SoundEvent> PLAYER_HEARTBEAT =
            registerVariableRangeSound("player_heartbeat");
    public static final RegistryObject<SoundEvent> INFECTION_STAGE_1 =
            registerVariableRangeSound("infection_stage_1");
    public static final RegistryObject<SoundEvent> INFECTION_STAGE_2 =
            registerVariableRangeSound("infection_stage_2");
    public static final RegistryObject<SoundEvent> INFECTION_STAGE_3 =
            registerVariableRangeSound("infection_stage_3");

    public static final RegistryObject<SoundEvent> PULSING_HEART_BEAT =
            registerVariableRangeSound("pulsing_heart_beat");

    public static final RegistryObject<SoundEvent> SYNAPSE_SHOCK =
            registerVariableRangeSound("synapse_shock");

    public static final RegistryObject<SoundEvent> SYNAPSE_RUPTURE =
            registerVariableRangeSound("synapse_rupture");

    public static final RegistryObject<SoundEvent> DIGESTOR_CHURN =
            registerVariableRangeSound("digestor_churn");

    public static final RegistryObject<SoundEvent> HIVE_EYE_SCREECH =
            registerVariableRangeSound("hive.eye_screech");
    public static final RegistryObject<SoundEvent> HIVE_ALARM =
            registerVariableRangeSound("hive.alarm");
    public static final RegistryObject<SoundEvent> HIVE_AMBIENT =
            registerVariableRangeSound("hive.ambient");
    public static final RegistryObject<SoundEvent> HIVE_AMBIENT_CLOSE =
            registerVariableRangeSound("hive.ambient_close");
    public static final RegistryObject<SoundEvent> HIVE_PULSE =
            registerVariableRangeSound("hive.pulse");
    public static final RegistryObject<SoundEvent> HIVE_AMBIENT_TONAL_STINGER =
            registerVariableRangeSound("hive.ambient_tonal_stinger");

    public static final RegistryObject<SoundEvent> HIVE_AMB_SURFACE =
            registerVariableRangeSound("hive.ambient_surface");
    public static final RegistryObject<SoundEvent> HIVE_AMB_DEEP =
            registerVariableRangeSound("hive.ambient_deep");
    public static final RegistryObject<SoundEvent> HIVE_AMB_CORE =
            registerVariableRangeSound("hive.ambient_core");
    public static final RegistryObject<SoundEvent> HIVE_AMB_THRESHOLD =
            registerVariableRangeSound("hive.ambient_threshold");

    public static final RegistryObject<SoundEvent> ZONE_STINGER_INTENSIFY =
            registerVariableRangeSound("hive.zone_stinger_intensify");
    public static final RegistryObject<SoundEvent> ZONE_STINGER_RELEASE =
            registerVariableRangeSound("hive.zone_stinger_release");
    public static final RegistryObject<SoundEvent> ZONE_STINGER_DEEP =
            registerVariableRangeSound("hive.zone_stinger_deep");

    public static final RegistryObject<SoundEvent> FLESH_BLOCK_STEP =
            registerVariableRangeSound("flesh_block_step");
    public static final RegistryObject<SoundEvent> HIVE_BLOCK_PLACE =
            registerVariableRangeSound("hive.block_place");
    public static final RegistryObject<SoundEvent> HIVE_BLOCK_BREAK =
            registerVariableRangeSound("hive.block_break");
    public static final RegistryObject<SoundEvent> HIVE_SPREAD =
            registerVariableRangeSound("hive.spread");
    public static final RegistryObject<SoundEvent> COMBAT_FLESH_HIT =
            registerVariableRangeSound("combat.flesh_hit");
    public static final RegistryObject<SoundEvent> COMBAT_FLESH_HIT_DEEP =
            registerVariableRangeSound("combat.flesh_hit_deep");
    public static final RegistryObject<SoundEvent> COMBAT_DISMEMBER =
            registerVariableRangeSound("combat.dismember");
    public static final RegistryObject<SoundEvent> COMBAT_ARMOR_DEFLECT =
            registerVariableRangeSound("combat.armor_deflect");
    public static final RegistryObject<SoundEvent> COMBAT_BLOCK_STAB =
            registerVariableRangeSound("combat.block_stab");

    public static final RegistryObject<SoundEvent> HIVE_DETAIL_FLOW =
            registerVariableRangeSound("hive.detail_flow");
    public static final RegistryObject<SoundEvent> HIVE_DETAIL_MEMBRANE =
            registerVariableRangeSound("hive.detail_membrane");
    public static final RegistryObject<SoundEvent> HIVE_DETAIL_BUBBLES =
            registerVariableRangeSound("hive.detail_bubbles");
    public static final RegistryObject<SoundEvent> HIVE_DETAIL_CREAK =
            registerVariableRangeSound("hive.detail_creak");
    public static final RegistryObject<SoundEvent> HIVE_DETAIL_SCUTTLE =
            registerVariableRangeSound("hive.detail_scuttle");

    public static final RegistryObject<SoundEvent> HIVE_SPAWN_ALERT =
            registerVariableRangeSound("hive.spawn_alert");
    public static final RegistryObject<SoundEvent> HIVE_SPAWN_ATTACK =
            registerVariableRangeSound("hive.spawn_attack");
    public static final RegistryObject<SoundEvent> HIVE_SPAWN_IDLE =
            registerVariableRangeSound("hive.spawn_idle");
    public static final RegistryObject<SoundEvent> HIVE_SPAWN_HURT =
            registerVariableRangeSound("hive.spawn_hurt");
    public static final RegistryObject<SoundEvent> HIVE_SPAWN_HURT_CRITICAL =
            registerVariableRangeSound("hive.spawn_hurt_critical");
    public static final RegistryObject<SoundEvent> HIVE_SPAWN_SKELETON_WHIP =
            registerVariableRangeSound("hive.spawn_skeleton_whip");
    public static final RegistryObject<SoundEvent> HIVE_SPAWN_SKELETON_BLADE =
            registerVariableRangeSound("hive.spawn_skeleton_blade");
    public static final RegistryObject<SoundEvent> HIVE_SPAWN_SKELETON_BONECRACK =
            registerVariableRangeSound("hive.spawn_skeleton_bonecrack");
    public static final RegistryObject<SoundEvent> HIVE_SPAWN_CREEPER_SAC =
            registerVariableRangeSound("hive.spawn_creeper_sac");
    public static final RegistryObject<SoundEvent> HIVE_SPAWN_CREEPER_CRAWL =
            registerVariableRangeSound("hive.spawn_creeper_crawl");
    public static final RegistryObject<SoundEvent> HIVE_SPAWN_CREEPER_DETONATE =
            registerVariableRangeSound("hive.spawn_creeper_detonate");
    public static final RegistryObject<SoundEvent> HIVE_AMALGAM_SHUFFLE =
            registerVariableRangeSound("hive.amalgam_shuffle");
    public static final RegistryObject<SoundEvent> HIVE_AMALGAM_BREATH =
            registerVariableRangeSound("hive.amalgam_breath");
    public static final RegistryObject<SoundEvent> HIVE_AMALGAM_SLAM =
            registerVariableRangeSound("hive.amalgam_slam");
    public static final RegistryObject<SoundEvent> HIVE_SPAWN_DEATH =
            registerVariableRangeSound("hive.spawn_death");

    public static final RegistryObject<SoundEvent> CREEPER_RUPTURE =
            registerVariableRangeSound("creeper_rupture");

    public static final RegistryObject<SoundEvent> AMALGAMATION_FUSE =
            registerVariableRangeSound("amalgamation_fuse");

    public static final RegistryObject<SoundEvent> BONE_DEFLECT =
            registerVariableRangeSound("bone_deflect");

    public static final RegistryObject<SoundEvent> ACID_SPLASH =
            registerVariableRangeSound("acid_splash");

    public static final RegistryObject<SoundEvent> PUSTULE_BURST =
            registerVariableRangeSound("pustule_burst");

    // Пакет 6 «Игрок»: споры выходят наружу (гранула, облако)
    public static final RegistryObject<SoundEvent> SPORE_PUFF =
            registerVariableRangeSound("spore_puff");

    public static final RegistryObject<SoundEvent> FLESH_AMALGAM_HURT =
            registerVariableRangeSound("flesh_amalgam_hurt");

    public static final RegistryObject<SoundEvent> FLESH_AMALGAM_DEATH =
            registerVariableRangeSound("flesh_amalgam_death");


    public static final RegistryObject<SoundEvent> HIVE_MEMBRANE_PLACE = registerVariableRangeSound("block.hive_membrane.place");
    public static final RegistryObject<SoundEvent> HIVE_MEMBRANE_STEP = registerVariableRangeSound("block.hive_membrane.step");
    public static final RegistryObject<SoundEvent> SYNAPSE_NODE_PULSE = registerVariableRangeSound("block.synapse_node.pulse");
    public static final RegistryObject<SoundEvent> INCUBATION_CYST_RUPTURE = registerVariableRangeSound("entity.incubation_cyst.rupture");
    public static final RegistryObject<SoundEvent> INCUBATION_CYST_AMBIENT = registerVariableRangeSound("entity.incubation_cyst.ambient");
    public static final RegistryObject<SoundEvent> SINEW_SHIELD_BLOCK = registerVariableRangeSound("entity.sinew_shield.block");
    public static final RegistryObject<SoundEvent> OSSIFIED_SCYTHE_SWING = registerVariableRangeSound("item.ossified_scythe.swing");
    public static final RegistryObject<SoundEvent> OSSIFIED_SCYTHE_HIT = registerVariableRangeSound("item.ossified_scythe.hit");
    public static final RegistryObject<SoundEvent> BONE_SCYTHE_SWING = registerVariableRangeSound("item.bone_scythe.swing");
    public static final RegistryObject<SoundEvent> BONE_SCYTHE_HIT = registerVariableRangeSound("item.bone_scythe.hit");
    public static final RegistryObject<SoundEvent> PUSTULE_GRENADE_IMPACT = registerVariableRangeSound("entity.pustule_grenade.impact");
    public static final RegistryObject<SoundEvent> PUSTULE_GRENADE_THROW = registerVariableRangeSound("entity.pustule_grenade.throw");
    public static final RegistryObject<SoundEvent> PURIFIER_LAMP_IGNITE = registerVariableRangeSound("block.purifier_lamp.ignite");
    public static final RegistryObject<SoundEvent> PURIFICATION_VIAL_BREAK = registerVariableRangeSound("item.purification_vial.break");


    public static final RegistryObject<SoundEvent> INFECTED_ENDERMAN_AMBIENT =
            registerVariableRangeSound("entity.infected_enderman.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_ENDERMAN_ATTACK =
            registerVariableRangeSound("entity.infected_enderman.attack");
    public static final RegistryObject<SoundEvent> INFECTED_ENDERMAN_HURT =
            registerVariableRangeSound("entity.infected_enderman.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_ENDERMAN_DEATH =
            registerVariableRangeSound("entity.infected_enderman.death");
    public static final RegistryObject<SoundEvent> INFECTED_SLIME_AMBIENT =
            registerVariableRangeSound("entity.infected_slime.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_SLIME_ATTACK =
            registerVariableRangeSound("entity.infected_slime.attack");
    public static final RegistryObject<SoundEvent> INFECTED_SLIME_HURT =
            registerVariableRangeSound("entity.infected_slime.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_SLIME_DEATH =
            registerVariableRangeSound("entity.infected_slime.death");
    public static final RegistryObject<SoundEvent> INFECTED_VINDICATOR_AMBIENT =
            registerVariableRangeSound("entity.infected_vindicator.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_VINDICATOR_ATTACK =
            registerVariableRangeSound("entity.infected_vindicator.attack");
    public static final RegistryObject<SoundEvent> INFECTED_VINDICATOR_HURT =
            registerVariableRangeSound("entity.infected_vindicator.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_VINDICATOR_DEATH =
            registerVariableRangeSound("entity.infected_vindicator.death");
    public static final RegistryObject<SoundEvent> INFECTED_PILLAGER_AMBIENT =
            registerVariableRangeSound("entity.infected_pillager.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_PILLAGER_ATTACK =
            registerVariableRangeSound("entity.infected_pillager.attack");
    public static final RegistryObject<SoundEvent> INFECTED_PILLAGER_HURT =
            registerVariableRangeSound("entity.infected_pillager.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_PILLAGER_DEATH =
            registerVariableRangeSound("entity.infected_pillager.death");
    public static final RegistryObject<SoundEvent> INFECTED_WITCH_AMBIENT =
            registerVariableRangeSound("entity.infected_witch.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_WITCH_ATTACK =
            registerVariableRangeSound("entity.infected_witch.attack");
    public static final RegistryObject<SoundEvent> INFECTED_WITCH_HURT =
            registerVariableRangeSound("entity.infected_witch.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_WITCH_DEATH =
            registerVariableRangeSound("entity.infected_witch.death");
    public static final RegistryObject<SoundEvent> INFECTED_EVOKER_AMBIENT =
            registerVariableRangeSound("entity.infected_evoker.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_EVOKER_ATTACK =
            registerVariableRangeSound("entity.infected_evoker.attack");
    public static final RegistryObject<SoundEvent> INFECTED_EVOKER_HURT =
            registerVariableRangeSound("entity.infected_evoker.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_EVOKER_DEATH =
            registerVariableRangeSound("entity.infected_evoker.death");
    public static final RegistryObject<SoundEvent> INFECTED_RAVAGER_AMBIENT =
            registerVariableRangeSound("entity.infected_ravager.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_RAVAGER_ATTACK =
            registerVariableRangeSound("entity.infected_ravager.attack");
    public static final RegistryObject<SoundEvent> INFECTED_RAVAGER_HURT =
            registerVariableRangeSound("entity.infected_ravager.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_RAVAGER_DEATH =
            registerVariableRangeSound("entity.infected_ravager.death");

    // Sound sets for infected mobs that have no entity class in 4.11.0 yet:
    // registered so the sounds.json events and subtitles resolve; no call sites.
    public static final RegistryObject<SoundEvent> INFECTED_BLAZE_AMBIENT =
            registerVariableRangeSound("entity.infected_blaze.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_BLAZE_ATTACK =
            registerVariableRangeSound("entity.infected_blaze.attack");
    public static final RegistryObject<SoundEvent> INFECTED_BLAZE_HURT =
            registerVariableRangeSound("entity.infected_blaze.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_BLAZE_DEATH =
            registerVariableRangeSound("entity.infected_blaze.death");
    public static final RegistryObject<SoundEvent> INFECTED_BOGGED_AMBIENT =
            registerVariableRangeSound("entity.infected_bogged.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_BOGGED_ATTACK =
            registerVariableRangeSound("entity.infected_bogged.attack");
    public static final RegistryObject<SoundEvent> INFECTED_BOGGED_HURT =
            registerVariableRangeSound("entity.infected_bogged.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_BOGGED_DEATH =
            registerVariableRangeSound("entity.infected_bogged.death");
    public static final RegistryObject<SoundEvent> INFECTED_BREEZE_AMBIENT =
            registerVariableRangeSound("entity.infected_breeze.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_BREEZE_ATTACK =
            registerVariableRangeSound("entity.infected_breeze.attack");
    public static final RegistryObject<SoundEvent> INFECTED_BREEZE_HURT =
            registerVariableRangeSound("entity.infected_breeze.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_BREEZE_DEATH =
            registerVariableRangeSound("entity.infected_breeze.death");
    public static final RegistryObject<SoundEvent> INFECTED_CAVE_SPIDER_AMBIENT =
            registerVariableRangeSound("entity.infected_cave_spider.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_CAVE_SPIDER_ATTACK =
            registerVariableRangeSound("entity.infected_cave_spider.attack");
    public static final RegistryObject<SoundEvent> INFECTED_CAVE_SPIDER_HURT =
            registerVariableRangeSound("entity.infected_cave_spider.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_CAVE_SPIDER_DEATH =
            registerVariableRangeSound("entity.infected_cave_spider.death");
    public static final RegistryObject<SoundEvent> INFECTED_CREAKING_AMBIENT =
            registerVariableRangeSound("entity.infected_creaking.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_CREAKING_ATTACK =
            registerVariableRangeSound("entity.infected_creaking.attack");
    public static final RegistryObject<SoundEvent> INFECTED_CREAKING_HURT =
            registerVariableRangeSound("entity.infected_creaking.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_CREAKING_DEATH =
            registerVariableRangeSound("entity.infected_creaking.death");
    public static final RegistryObject<SoundEvent> INFECTED_DROWNED_AMBIENT =
            registerVariableRangeSound("entity.infected_drowned.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_DROWNED_ATTACK =
            registerVariableRangeSound("entity.infected_drowned.attack");
    public static final RegistryObject<SoundEvent> INFECTED_DROWNED_HURT =
            registerVariableRangeSound("entity.infected_drowned.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_DROWNED_DEATH =
            registerVariableRangeSound("entity.infected_drowned.death");
    public static final RegistryObject<SoundEvent> INFECTED_ELDER_GUARDIAN_AMBIENT =
            registerVariableRangeSound("entity.infected_elder_guardian.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_ELDER_GUARDIAN_ATTACK =
            registerVariableRangeSound("entity.infected_elder_guardian.attack");
    public static final RegistryObject<SoundEvent> INFECTED_ELDER_GUARDIAN_HURT =
            registerVariableRangeSound("entity.infected_elder_guardian.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_ELDER_GUARDIAN_DEATH =
            registerVariableRangeSound("entity.infected_elder_guardian.death");
    public static final RegistryObject<SoundEvent> INFECTED_ENDERMITE_AMBIENT =
            registerVariableRangeSound("entity.infected_endermite.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_ENDERMITE_ATTACK =
            registerVariableRangeSound("entity.infected_endermite.attack");
    public static final RegistryObject<SoundEvent> INFECTED_ENDERMITE_HURT =
            registerVariableRangeSound("entity.infected_endermite.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_ENDERMITE_DEATH =
            registerVariableRangeSound("entity.infected_endermite.death");
    public static final RegistryObject<SoundEvent> INFECTED_GHAST_AMBIENT =
            registerVariableRangeSound("entity.infected_ghast.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_GHAST_ATTACK =
            registerVariableRangeSound("entity.infected_ghast.attack");
    public static final RegistryObject<SoundEvent> INFECTED_GHAST_HURT =
            registerVariableRangeSound("entity.infected_ghast.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_GHAST_DEATH =
            registerVariableRangeSound("entity.infected_ghast.death");
    public static final RegistryObject<SoundEvent> INFECTED_GUARDIAN_AMBIENT =
            registerVariableRangeSound("entity.infected_guardian.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_GUARDIAN_ATTACK =
            registerVariableRangeSound("entity.infected_guardian.attack");
    public static final RegistryObject<SoundEvent> INFECTED_GUARDIAN_HURT =
            registerVariableRangeSound("entity.infected_guardian.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_GUARDIAN_DEATH =
            registerVariableRangeSound("entity.infected_guardian.death");
    public static final RegistryObject<SoundEvent> INFECTED_HOGLIN_AMBIENT =
            registerVariableRangeSound("entity.infected_hoglin.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_HOGLIN_ATTACK =
            registerVariableRangeSound("entity.infected_hoglin.attack");
    public static final RegistryObject<SoundEvent> INFECTED_HOGLIN_HURT =
            registerVariableRangeSound("entity.infected_hoglin.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_HOGLIN_DEATH =
            registerVariableRangeSound("entity.infected_hoglin.death");
    public static final RegistryObject<SoundEvent> INFECTED_HUSK_AMBIENT =
            registerVariableRangeSound("entity.infected_husk.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_HUSK_ATTACK =
            registerVariableRangeSound("entity.infected_husk.attack");
    public static final RegistryObject<SoundEvent> INFECTED_HUSK_HURT =
            registerVariableRangeSound("entity.infected_husk.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_HUSK_DEATH =
            registerVariableRangeSound("entity.infected_husk.death");
    public static final RegistryObject<SoundEvent> INFECTED_ILLUSIONER_AMBIENT =
            registerVariableRangeSound("entity.infected_illusioner.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_ILLUSIONER_ATTACK =
            registerVariableRangeSound("entity.infected_illusioner.attack");
    public static final RegistryObject<SoundEvent> INFECTED_ILLUSIONER_HURT =
            registerVariableRangeSound("entity.infected_illusioner.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_ILLUSIONER_DEATH =
            registerVariableRangeSound("entity.infected_illusioner.death");
    public static final RegistryObject<SoundEvent> INFECTED_MAGMA_CUBE_AMBIENT =
            registerVariableRangeSound("entity.infected_magma_cube.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_MAGMA_CUBE_ATTACK =
            registerVariableRangeSound("entity.infected_magma_cube.attack");
    public static final RegistryObject<SoundEvent> INFECTED_MAGMA_CUBE_HURT =
            registerVariableRangeSound("entity.infected_magma_cube.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_MAGMA_CUBE_DEATH =
            registerVariableRangeSound("entity.infected_magma_cube.death");
    public static final RegistryObject<SoundEvent> INFECTED_PHANTOM_AMBIENT =
            registerVariableRangeSound("entity.infected_phantom.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_PHANTOM_ATTACK =
            registerVariableRangeSound("entity.infected_phantom.attack");
    public static final RegistryObject<SoundEvent> INFECTED_PHANTOM_HURT =
            registerVariableRangeSound("entity.infected_phantom.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_PHANTOM_DEATH =
            registerVariableRangeSound("entity.infected_phantom.death");
    public static final RegistryObject<SoundEvent> INFECTED_PIGLIN_AMBIENT =
            registerVariableRangeSound("entity.infected_piglin.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_PIGLIN_ATTACK =
            registerVariableRangeSound("entity.infected_piglin.attack");
    public static final RegistryObject<SoundEvent> INFECTED_PIGLIN_HURT =
            registerVariableRangeSound("entity.infected_piglin.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_PIGLIN_DEATH =
            registerVariableRangeSound("entity.infected_piglin.death");
    public static final RegistryObject<SoundEvent> INFECTED_PIGLIN_BRUTE_AMBIENT =
            registerVariableRangeSound("entity.infected_piglin_brute.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_PIGLIN_BRUTE_ATTACK =
            registerVariableRangeSound("entity.infected_piglin_brute.attack");
    public static final RegistryObject<SoundEvent> INFECTED_PIGLIN_BRUTE_HURT =
            registerVariableRangeSound("entity.infected_piglin_brute.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_PIGLIN_BRUTE_DEATH =
            registerVariableRangeSound("entity.infected_piglin_brute.death");
    public static final RegistryObject<SoundEvent> INFECTED_SHULKER_AMBIENT =
            registerVariableRangeSound("entity.infected_shulker.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_SHULKER_ATTACK =
            registerVariableRangeSound("entity.infected_shulker.attack");
    public static final RegistryObject<SoundEvent> INFECTED_SHULKER_HURT =
            registerVariableRangeSound("entity.infected_shulker.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_SHULKER_DEATH =
            registerVariableRangeSound("entity.infected_shulker.death");
    public static final RegistryObject<SoundEvent> INFECTED_SILVERFISH_AMBIENT =
            registerVariableRangeSound("entity.infected_silverfish.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_SILVERFISH_ATTACK =
            registerVariableRangeSound("entity.infected_silverfish.attack");
    public static final RegistryObject<SoundEvent> INFECTED_SILVERFISH_HURT =
            registerVariableRangeSound("entity.infected_silverfish.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_SILVERFISH_DEATH =
            registerVariableRangeSound("entity.infected_silverfish.death");
    public static final RegistryObject<SoundEvent> INFECTED_STRAY_AMBIENT =
            registerVariableRangeSound("entity.infected_stray.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_STRAY_ATTACK =
            registerVariableRangeSound("entity.infected_stray.attack");
    public static final RegistryObject<SoundEvent> INFECTED_STRAY_HURT =
            registerVariableRangeSound("entity.infected_stray.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_STRAY_DEATH =
            registerVariableRangeSound("entity.infected_stray.death");
    public static final RegistryObject<SoundEvent> INFECTED_VEX_AMBIENT =
            registerVariableRangeSound("entity.infected_vex.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_VEX_ATTACK =
            registerVariableRangeSound("entity.infected_vex.attack");
    public static final RegistryObject<SoundEvent> INFECTED_VEX_HURT =
            registerVariableRangeSound("entity.infected_vex.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_VEX_DEATH =
            registerVariableRangeSound("entity.infected_vex.death");
    public static final RegistryObject<SoundEvent> INFECTED_WARDEN_AMBIENT =
            registerVariableRangeSound("entity.infected_warden.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_WARDEN_ATTACK =
            registerVariableRangeSound("entity.infected_warden.attack");
    public static final RegistryObject<SoundEvent> INFECTED_WARDEN_HURT =
            registerVariableRangeSound("entity.infected_warden.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_WARDEN_DEATH =
            registerVariableRangeSound("entity.infected_warden.death");
    public static final RegistryObject<SoundEvent> INFECTED_WITHER_AMBIENT =
            registerVariableRangeSound("entity.infected_wither.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_WITHER_ATTACK =
            registerVariableRangeSound("entity.infected_wither.attack");
    public static final RegistryObject<SoundEvent> INFECTED_WITHER_HURT =
            registerVariableRangeSound("entity.infected_wither.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_WITHER_DEATH =
            registerVariableRangeSound("entity.infected_wither.death");
    public static final RegistryObject<SoundEvent> INFECTED_WITHER_SKELETON_AMBIENT =
            registerVariableRangeSound("entity.infected_wither_skeleton.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_WITHER_SKELETON_ATTACK =
            registerVariableRangeSound("entity.infected_wither_skeleton.attack");
    public static final RegistryObject<SoundEvent> INFECTED_WITHER_SKELETON_HURT =
            registerVariableRangeSound("entity.infected_wither_skeleton.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_WITHER_SKELETON_DEATH =
            registerVariableRangeSound("entity.infected_wither_skeleton.death");
    public static final RegistryObject<SoundEvent> INFECTED_ZOGLIN_AMBIENT =
            registerVariableRangeSound("entity.infected_zoglin.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_ZOGLIN_ATTACK =
            registerVariableRangeSound("entity.infected_zoglin.attack");
    public static final RegistryObject<SoundEvent> INFECTED_ZOGLIN_HURT =
            registerVariableRangeSound("entity.infected_zoglin.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_ZOGLIN_DEATH =
            registerVariableRangeSound("entity.infected_zoglin.death");
    public static final RegistryObject<SoundEvent> INFECTED_ZOMBIE_VILLAGER_AMBIENT =
            registerVariableRangeSound("entity.infected_zombie_villager.ambient");
    public static final RegistryObject<SoundEvent> INFECTED_ZOMBIE_VILLAGER_ATTACK =
            registerVariableRangeSound("entity.infected_zombie_villager.attack");
    public static final RegistryObject<SoundEvent> INFECTED_ZOMBIE_VILLAGER_HURT =
            registerVariableRangeSound("entity.infected_zombie_villager.hurt");
    public static final RegistryObject<SoundEvent> INFECTED_ZOMBIE_VILLAGER_DEATH =
            registerVariableRangeSound("entity.infected_zombie_villager.death");
    private ModSounds() {
    }

    private static RegistryObject<SoundEvent> registerVariableRangeSound(String name) {
        ResourceLocation soundId = new ResourceLocation(CarnisMod.MOD_ID, name);
        return SOUND_EVENTS.register(
                name,
                () -> SoundEvent.createVariableRangeEvent(soundId)
        );
    }

    public static void register(IEventBus modEventBus) {
        SOUND_EVENTS.register(modEventBus);
    }
}
