package com.carnis.mod.compat;

import com.carnis.mod.CarnisMod;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.fml.ModList;

/**
 * Reflection bridge to Patchouli's API. This class must not import Patchouli types:
 * it loads without the mod present and simply reports {@link #patchouliLoaded()}.
 */
public final class PatchouliJournalBridge {
    private static final ResourceLocation JOURNAL = new ResourceLocation(CarnisMod.MOD_ID, "research_journal");

    private PatchouliJournalBridge() {
    }

    public static boolean patchouliLoaded() {
        return ModList.get().isLoaded("patchouli");
    }

    /**
     * Opens the Research Journal book in the Patchouli client.
     * Call only on the logical client thread.
     *
     * @return {@code true} when the book was handed to the Patchouli client;
     *         {@code false} when the call failed or Patchouli is a stub,
     *         so the caller can fall back to the built-in screen.
     */
    public static boolean tryOpenOnClient() {
        try {
            Class<?> api = Class.forName("vazkii.patchouli.api.PatchouliAPI");
            Object instance = api.getMethod("get").invoke(null);
            Class<?> iface = Class.forName("vazkii.patchouli.api.PatchouliAPI$IPatchouliAPI");
            if (!iface.isInstance(instance)) {
                CarnisMod.LOGGER.warn("Patchouli API object has an unexpected type; keeping the built-in screen");
                return false;
            }
            boolean stub = (Boolean) iface.getMethod("isStub").invoke(instance);
            if (stub) {
                CarnisMod.LOGGER.warn("Patchouli API stub resolved; keeping the built-in screen");
                return false;
            }
            iface.getMethod("openBookGUI", ResourceLocation.class).invoke(instance, JOURNAL);
            return true;
        } catch (Throwable t) {
            CarnisMod.LOGGER.warn("Patchouli present but failed to open {}", JOURNAL, t);
            return false;
        }
    }
}
