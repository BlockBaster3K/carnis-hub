package com.carnis.mod.client;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.client.gui.InfectionVeinsOverlay;
import com.carnis.mod.client.gui.PhantomEyesOverlay;
import com.carnis.mod.client.hud.BiomassHudOverlay;
import com.carnis.mod.client.renderer.FleshAmalgamRenderer;
import com.carnis.mod.client.renderer.FleshbornRenderer;
import com.carnis.mod.client.renderer.DartRenderer;
import com.carnis.mod.client.renderer.PulsingHeartRenderer;
import com.carnis.mod.client.renderer.HiveEyeRenderer;
import com.carnis.mod.init.ModBlockEntities;
import com.carnis.mod.init.ModEntities;
import net.minecraft.client.renderer.entity.ZombieRenderer;
import net.minecraft.client.renderer.entity.SkeletonRenderer;
import net.minecraft.client.renderer.entity.CreeperRenderer;
import net.minecraft.client.renderer.entity.SpiderRenderer;

import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.EntityRenderersEvent;
import net.minecraftforge.client.event.RegisterGuiOverlaysEvent;
import net.minecraftforge.client.gui.overlay.VanillaGuiOverlay;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

@Mod.EventBusSubscriber(
        modid = CarnisMod.MOD_ID,
        bus = Mod.EventBusSubscriber.Bus.MOD,
        value = Dist.CLIENT
)
public final class ClientModEvents {
    private ClientModEvents() {
    }

    @SubscribeEvent
    public static void onRegisterRenderers(
            EntityRenderersEvent.RegisterRenderers event
    ) {
        event.registerEntityRenderer(ModEntities.HIVE_SENTINEL.get(), com.carnis.mod.client.renderer.HiveSentinelRenderer::new);
        event.registerEntityRenderer(ModEntities.CEREBRAL_NEXUS.get(), com.carnis.mod.client.renderer.CerebralNexusRenderer::new);
        event.registerEntityRenderer(ModEntities.BIOMASS_MAGGOT.get(), com.carnis.mod.client.renderer.BiomassMaggotRenderer::new);
        event.registerEntityRenderer(ModEntities.BROOD_LARVA.get(), com.carnis.mod.client.renderer.BroodLarvaRenderer::new);
        event.registerEntityRenderer(ModEntities.SKYSTALKER.get(), com.carnis.mod.client.renderer.CarnisSkystalkerRenderer::new);
        event.registerEntityRenderer(ModEntities.PARASITIC_TENDRIL.get(), com.carnis.mod.client.renderer.ParasiticTendrilRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_ZOMBIE.get(), com.carnis.mod.client.renderer.InfectedZombieRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_SKELETON.get(), com.carnis.mod.client.renderer.InfectedSkeletonRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_CREEPER.get(), com.carnis.mod.client.renderer.InfectedCreeperRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_SPIDER.get(), com.carnis.mod.client.renderer.InfectedSpiderRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_ENDERMAN.get(), com.carnis.mod.client.renderer.InfectedEndermanRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_ENDERMAN_B.get(), com.carnis.mod.client.renderer.InfectedEndermanBRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_SLIME.get(), com.carnis.mod.client.renderer.InfectedSlimeRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_SLIME_B.get(), com.carnis.mod.client.renderer.InfectedSlimeBRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_VINDICATOR.get(), com.carnis.mod.client.renderer.InfectedVindicatorRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_VINDICATOR_B.get(), com.carnis.mod.client.renderer.InfectedVindicatorBRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_PILLAGER.get(), com.carnis.mod.client.renderer.InfectedPillagerRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_PILLAGER_B.get(), com.carnis.mod.client.renderer.InfectedPillagerBRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_WITCH.get(), com.carnis.mod.client.renderer.InfectedWitchRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_WITCH_B.get(), com.carnis.mod.client.renderer.InfectedWitchBRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_EVOKER.get(), com.carnis.mod.client.renderer.InfectedEvokerRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_EVOKER_B.get(), com.carnis.mod.client.renderer.InfectedEvokerBRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_RAVAGER.get(), com.carnis.mod.client.renderer.InfectedRavagerRenderer::new);
        event.registerEntityRenderer(ModEntities.INFECTED_RAVAGER_B.get(), com.carnis.mod.client.renderer.InfectedRavagerBRenderer::new);

        event.registerEntityRenderer(ModEntities.FLESH_SPAT.get(), net.minecraft.client.renderer.entity.ThrownItemRenderer::new);
        event.registerEntityRenderer(ModEntities.AMALGAM_BILE.get(), net.minecraft.client.renderer.entity.ThrownItemRenderer::new);
        event.registerEntityRenderer(ModEntities.HIVE_SPORE_CLOUD.get(), net.minecraft.client.renderer.entity.NoopRenderer::new);
        event.registerEntityRenderer(ModEntities.CARNIS_SPORE_BOMB.get(), net.minecraft.client.renderer.entity.ThrownItemRenderer::new);
        event.registerEntityRenderer(ModEntities.INOCULATOR_DART.get(), DartRenderer::new);
        event.registerEntityRenderer(ModEntities.VIRAL_DART.get(), DartRenderer::new);
        event.registerEntityRenderer(ModEntities.PURIFICATION_DART.get(), DartRenderer::new);
        event.registerEntityRenderer(ModEntities.PUSTULE_GRENADE.get(), net.minecraft.client.renderer.entity.ThrownItemRenderer::new);
        event.registerEntityRenderer(ModEntities.BONE_NEEDLE.get(), com.carnis.mod.client.renderer.BoneNeedleRenderer::new);
        event.registerEntityRenderer(ModEntities.ACID_LOB.get(), net.minecraft.client.renderer.entity.ThrownItemRenderer::new);
        event.registerEntityRenderer(ModEntities.SPORE_PELLET.get(), net.minecraft.client.renderer.entity.ThrownItemRenderer::new);
        event.registerEntityRenderer(ModEntities.ACID_PUDDLE.get(), net.minecraft.client.renderer.entity.NoopRenderer::new);
        event.registerBlockEntityRenderer(
                ModBlockEntities.PULSING_HEART.get(),
                PulsingHeartRenderer::new
        );
        event.registerBlockEntityRenderer(ModBlockEntities.HIVE_EYE.get(), HiveEyeRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.STOMACH_POOL.get(), com.carnis.mod.client.renderer.StomachPoolRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.ABYSSAL_MAW.get(), com.carnis.mod.client.renderer.StomachPoolRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.NERVE_PILLAR.get(), com.carnis.mod.client.renderer.NervePillarRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.FLESH_VEINS.get(), com.carnis.mod.client.renderer.FleshVeinsRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.FLESH_TRANSITION.get(), com.carnis.mod.client.renderer.FleshTransitionRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.PUSTULE_CLUSTER.get(), com.carnis.mod.client.renderer.PustuleClusterRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.NEURAL_MOSS.get(), com.carnis.mod.client.renderer.NeuralMossRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.SPORE_SPROUT.get(), com.carnis.mod.client.renderer.SporeSproutRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.SPORE_BLOOMER.get(), com.carnis.mod.client.renderer.SporeBloomerRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.EYE_RELAY.get(), com.carnis.mod.client.renderer.EyeRelayRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.ALL_SEEING_EYE.get(), com.carnis.mod.client.renderer.AllSeeingEyeRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.SENTINEL_SPIRE.get(), com.carnis.mod.client.renderer.SentinelSpireRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.NERVE_DOME_CORE.get(), com.carnis.mod.client.renderer.NerveDomeRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.THORN_WHIP.get(), com.carnis.mod.client.renderer.ThornWhipRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.FLESH_BULB.get(), com.carnis.mod.client.renderer.FleshBulbEmissiveRenderer::new);
        event.registerBlockEntityRenderer(ModBlockEntities.HIVE_STRUCTURE.get(), com.carnis.mod.client.renderer.HiveStructureRenderer::new);
        event.registerEntityRenderer(
                ModEntities.FLESH_AMALGAM.get(),
                FleshAmalgamRenderer::new
        );
        event.registerEntityRenderer(
                ModEntities.FLESHBORN.get(),
                FleshbornRenderer::new
        );
    }

    @SubscribeEvent
    public static void onRegisterReloadListeners(net.minecraftforge.client.event.RegisterClientReloadListenersEvent event) {
        event.registerReloadListener((net.minecraft.server.packs.resources.ResourceManagerReloadListener) manager -> {
            com.carnis.mod.client.renderer.GlowLight.clear();
            com.carnis.mod.client.renderer.HiveGlowBakery.clearCaches();
            com.carnis.mod.client.renderer.layer.OptionalGlowLayer.clearCaches();
        });
    }

    @SubscribeEvent
    public static void onRegisterParticles(net.minecraftforge.client.event.RegisterParticleProvidersEvent event) {
        event.registerSpriteSet(com.carnis.mod.init.ModParticles.BIOMASS_SPARK.get(),
                com.carnis.mod.client.particle.BiomassSparkParticle.Provider::new);
        event.registerSpriteSet(com.carnis.mod.init.ModParticles.PURIFIER_FLAME.get(),
                com.carnis.mod.client.particle.BiomassSparkParticle.Provider::new);
        event.registerSpriteSet(com.carnis.mod.init.ModParticles.MIASMA_CLOUD.get(),
                com.carnis.mod.client.particle.MiasmaCloudParticle.Provider::new);
        event.registerSpriteSet(com.carnis.mod.init.ModParticles.SPORE_DRIFT.get(),
                com.carnis.mod.client.particle.SporeDriftParticle.Provider::new);
        event.registerSpriteSet(com.carnis.mod.init.ModParticles.ACID_BUBBLE.get(),
                com.carnis.mod.client.particle.AcidBubbleParticle.Provider::new);
        event.registerSpriteSet(com.carnis.mod.init.ModParticles.BIO_SPLATTER.get(),
                com.carnis.mod.client.particle.BioSplatterParticle.Provider::new);
        event.registerSpriteSet(com.carnis.mod.init.ModParticles.CAUSTIC_POP.get(),
                com.carnis.mod.client.particle.CausticPopParticle.Provider::new);
        event.registerSpriteSet(com.carnis.mod.init.ModParticles.PSYCHIC_SHOCKWAVE.get(),
                com.carnis.mod.client.particle.PsychicShockwaveParticle.Provider::new);
        event.registerSpriteSet(com.carnis.mod.init.ModParticles.SYNAPSE_SPARK.get(),
                com.carnis.mod.client.particle.SynapseSparkParticle.Provider::new);
    }

    @SubscribeEvent
    public static void onClientSetup(net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent event) {
        event.enqueueWork(() -> {
            net.minecraft.client.renderer.ItemBlockRenderTypes.setRenderLayer(
                    com.carnis.mod.init.ModBlocks.EYE_RELAY.get(), net.minecraft.client.renderer.RenderType.cutout());
            net.minecraft.client.renderer.ItemBlockRenderTypes.setRenderLayer(
                    com.carnis.mod.init.ModBlocks.FLESH_VEINS.get(), net.minecraft.client.renderer.RenderType.cutout());
            net.minecraft.client.renderer.ItemBlockRenderTypes.setRenderLayer(
                    com.carnis.mod.init.ModFluids.SLUDGE_SOURCE.get(), net.minecraft.client.renderer.RenderType.translucent());
            net.minecraft.client.renderer.ItemBlockRenderTypes.setRenderLayer(
                    com.carnis.mod.init.ModFluids.SLUDGE_FLOWING.get(), net.minecraft.client.renderer.RenderType.translucent());
            net.minecraft.client.renderer.ItemBlockRenderTypes.setRenderLayer(
                    com.carnis.mod.init.ModFluids.GASTRIC_ACID_SOURCE.get(), net.minecraft.client.renderer.RenderType.translucent());
            net.minecraft.client.renderer.ItemBlockRenderTypes.setRenderLayer(
                    com.carnis.mod.init.ModFluids.GASTRIC_ACID_FLOWING.get(), net.minecraft.client.renderer.RenderType.translucent());
            // §6 (image-27): мембрана спор — альфа 0/255 → cutout (неровные края).
            // Отдельного блока flesh_membrane_block в 4.6.0 по-прежнему нет —
            // cutout выставлен только мембране спор. Текстура мембранного
            // блока (hive_membrane) 2026-12-01 перезаписана артом художника
            // flesh_membrane_block.png (решение владельца; см. README).
            net.minecraft.client.renderer.ItemBlockRenderTypes.setRenderLayer(
                    com.carnis.mod.init.ModBlocks.SPORE_MEMBRANE_LEAVES.get(), net.minecraft.client.renderer.RenderType.cutout());
        });
    }

    @SubscribeEvent
    public static void onRegisterGuiOverlays(
            RegisterGuiOverlaysEvent event
    ) {
        event.registerAbove(VanillaGuiOverlay.VIGNETTE.id(), "veins_overlay", new InfectionVeinsOverlay());
        event.registerAbove(VanillaGuiOverlay.VIGNETTE.id(), "phantom_eyes", new PhantomEyesOverlay());
        event.registerAbove(VanillaGuiOverlay.VIGNETTE.id(), "neuro_resonance", new com.carnis.mod.client.gui.overlay.NeuroResonanceOverlay());
        event.registerAboveAll("biomass_counter", new BiomassHudOverlay());
    }
}
