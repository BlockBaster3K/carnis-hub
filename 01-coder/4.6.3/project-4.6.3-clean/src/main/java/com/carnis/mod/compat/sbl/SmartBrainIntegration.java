package com.carnis.mod.compat.sbl;

import com.carnis.mod.compat.SmartBrainLibBridge;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.Brain;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Reflective bridge to the SBL-only implementation.
 *
 * This class deliberately has no references to SmartBrainLib types in its
 * constant pool. Entity source can therefore call it safely even when SBL is
 * absent; the implementation class is loaded only after the caller has checked
 * {@link com.carnis.mod.compat.SmartBrainLibBridge#isSblLoaded()}.
 */
public final class SmartBrainIntegration {
    private static final Logger LOGGER =
            LoggerFactory.getLogger(SmartBrainIntegration.class);
    private static final String IMPLEMENTATION =
            "com.carnis.mod.compat.sbl.impl.SblSmartBrainHooks";

    private static volatile SblBrainHooks hooks;
    private static volatile boolean failed;

    private SmartBrainIntegration() { }

    /** Loading the library is not proof that the mixin and its brain are active.
     * A vanilla Brain has no ATTACK_TARGET memory and getMemory would throw. */
    public static boolean isActive(LivingEntity entity) {
        if (!SmartBrainLibBridge.isSblLoaded() || entity.getBrain() == null
                || !entity.getBrain().checkMemory(
                        net.minecraft.world.entity.ai.memory.MemoryModuleType.ATTACK_TARGET,
                        net.minecraft.world.entity.ai.memory.MemoryStatus.REGISTERED)) {
            return false;
        }
        SblBrainHooks implementation = hooks();
        return implementation != null && implementation.isOwner(entity);
    }

    public static Brain.Provider<?> createBrainProvider(LivingEntity entity) {
        SblBrainHooks implementation = hooks();
        return implementation == null
                ? null
                : implementation.createBrainProvider(entity);
    }

    public static void tickBrain(LivingEntity entity) {
        if (isActive(entity)) {
            hooks().tickBrain(entity);
        }
    }

    private static SblBrainHooks hooks() {
        SblBrainHooks current = hooks;
        if (current != null) {
            return current;
        }
        if (failed) {
            return null;
        }

        synchronized (SmartBrainIntegration.class) {
            if (hooks != null) {
                return hooks;
            }
            if (failed) {
                return null;
            }
            try {
                Class<?> implementation = Class.forName(
                        IMPLEMENTATION,
                        true,
                        SmartBrainIntegration.class.getClassLoader()
                );
                hooks = (SblBrainHooks) implementation
                        .getDeclaredConstructor()
                        .newInstance();
            } catch (Throwable error) {
                failed = true;
                LOGGER.error(
                        "SmartBrainLib is loaded, but the Carnis SBL bridge "
                                + "could not be initialized; SBL brain integration "
                                + "is disabled for this session",
                        error
                );
            }
            return hooks;
        }
    }
}