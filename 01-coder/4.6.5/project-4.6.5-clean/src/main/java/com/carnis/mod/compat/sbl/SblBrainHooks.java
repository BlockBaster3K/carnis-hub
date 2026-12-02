package com.carnis.mod.compat.sbl;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.Brain;

/**
 * SBL-free contract used by entity classes.
 *
 * The implementation lives in {@code com.carnis.mod.compat.sbl.impl} and references
 * SmartBrainLib types. It is loaded reflectively only after
 * {@link com.carnis.mod.compat.SmartBrainLibBridge#isSblLoaded()} is true, so
 * no SBL class is resolved on a client/server without the library.
 */
public interface SblBrainHooks {
    boolean isOwner(LivingEntity entity);

    Brain.Provider<?> createBrainProvider(LivingEntity entity);

    void tickBrain(LivingEntity entity);

    void clearAttackTarget(LivingEntity entity);
}