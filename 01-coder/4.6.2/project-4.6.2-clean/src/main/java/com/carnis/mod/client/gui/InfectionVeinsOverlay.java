package com.carnis.mod.client.gui;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.client.data.ClientPlayerInfection;
import com.carnis.mod.config.CarnisConfig;
import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.api.distmarker.OnlyIn;
import net.minecraftforge.client.gui.overlay.ForgeGui;
import net.minecraftforge.client.gui.overlay.IGuiOverlay;

@OnlyIn(Dist.CLIENT)
public final class InfectionVeinsOverlay implements IGuiOverlay {
    private static final int BANDS = 10;
    private static final int FRAMES = 12;
    private static final int TICKS_PER_FRAME = 3;
    private static final int FRAME_H = 256;
    private static final int STRIP_H = FRAME_H * FRAMES;   // 3072

    private static final ResourceLocation[] VEINS = new ResourceLocation[BANDS];
    static {
        for (int i = 0; i < BANDS; i++) {
            VEINS[i] = new ResourceLocation(CarnisMod.MOD_ID,
                    String.format("textures/misc/vein_overlay_s%02d.png", i + 1));
        }
    }

    private static final int TEXTURE_SIZE = 256;
    private static final float HIGH_INFECTION_THRESHOLD = 70.0F;
    private static final double MIN_PULSE_SPEED = 0.055D;
    private static final double MAX_PULSE_SPEED = 0.180D;

    @Override
    public void render(
            ForgeGui gui,
            GuiGraphics guiGraphics,
            float partialTick,
            int screenWidth,
            int screenHeight
    ) {
        if (!CarnisConfig.CLIENT.veinOverlayEnabled.get()) {
            return;
        }

        float infectionLevel = ClientPlayerInfection.getInfectionLevel();

        if (infectionLevel <= 0.0F) {
            return;
        }

        ClientLevel level = gui.getMinecraft().level;

        if (level == null || screenWidth <= 0 || screenHeight <= 0) {
            return;
        }

        float configuredIntensity = CarnisConfig.CLIENT
                .veinOverlayIntensity
                .get()
                .floatValue();

        if (configuredIntensity <= 0.0F) {
            return;
        }

        float normalizedInfection = Mth.clamp(
                infectionLevel / 100.0F,
                0.0F,
                1.0F
        );
        float baseAlpha = 0.24F + 0.76F * normalizedInfection;
        double speed = Mth.lerp(
                normalizedInfection,
                MIN_PULSE_SPEED,
                MAX_PULSE_SPEED
        );
        double gameTime = level.getGameTime() + partialTick;
        float pulse = 0.72F + 0.28F * (float) (
                (Math.sin(gameTime * speed) + 1.0D) * 0.5D
        );
        int band = Mth.clamp((int) Math.ceil(infectionLevel / 10.0F), 1, BANDS);
        long ticks = (long) Math.floor(level.getGameTime() + partialTick);
        int frame = (int) Math.floorMod(ticks / TICKS_PER_FRAME, (long) FRAMES);
        float overlayAlpha = Mth.clamp(
                baseAlpha * pulse * configuredIntensity,
                0.0F,
                1.0F
        );

        gui.setupOverlayRenderState(true, false);
        RenderSystem.enableBlend();
        RenderSystem.defaultBlendFunc();

        try {
            RenderSystem.setShaderColor(
                    1.0F,
                    0.52F,
                    0.60F,
                    overlayAlpha
            );
            blitFullScreen(guiGraphics, screenWidth, screenHeight, VEINS[band - 1], frame);

            if (infectionLevel >= HIGH_INFECTION_THRESHOLD) {
                float severeInfection = Mth.clamp(
                        (infectionLevel - HIGH_INFECTION_THRESHOLD)
                                / (100.0F - HIGH_INFECTION_THRESHOLD),
                        0.0F,
                        1.0F
                );
                float darkeningAlpha = Mth.clamp(
                        configuredIntensity
                                * pulse
                                * (0.08F + 0.42F * severeInfection),
                        0.0F,
                        1.0F
                );

                RenderSystem.setShaderColor(
                        0.28F,
                        0.018F,
                        0.032F,
                        darkeningAlpha
                );
                blitFullScreen(guiGraphics, screenWidth, screenHeight, VEINS[band - 1], frame);
            }
            RenderSystem.setShaderColor(1.0F, 1.0F, 1.0F, 1.0F);
            int stage = com.carnis.mod.client.data.ClientInfectionData.stage();
            if (stage >= 3 && Math.floorMod(level.getGameTime(), 120L) < 5L) {
                int alpha = (int) (configuredIntensity * 24.0F);
                guiGraphics.fill(0, 0, screenWidth, screenHeight, (alpha << 24) | 0x356D42);
            }
            if (infectionLevel >= 100.0F) {
                int alpha = (int) (configuredIntensity * 45.0F * pulse);
                guiGraphics.fill(0, 0, screenWidth, screenHeight, (alpha << 24) | 0x110408);
            }
        } finally {
            RenderSystem.setShaderColor(1.0F, 1.0F, 1.0F, 1.0F);
            RenderSystem.defaultBlendFunc();
            RenderSystem.disableBlend();
            RenderSystem.enableDepthTest();
        }
    }

    private static void blitFullScreen(
            GuiGraphics guiGraphics,
            int screenWidth,
            int screenHeight,
            ResourceLocation texture,
            int frame
    ) {
        guiGraphics.blit(
                texture,
                0,
                0,
                screenWidth,
                screenHeight,
                0.0F,
                frame * FRAME_H,
                TEXTURE_SIZE,
                FRAME_H,
                TEXTURE_SIZE,
                STRIP_H
        );
    }
}
