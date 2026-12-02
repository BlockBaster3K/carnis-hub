package com.carnis.mod.mixin;

import com.carnis.mod.compat.sbl.SblBrainHooks;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.Brain;
import net.minecraft.world.entity.ai.memory.MemoryModuleType;
import net.tslat.smartbrainlib.api.SmartBrainOwner;
import net.tslat.smartbrainlib.api.core.SmartBrainProvider;
import net.tslat.smartbrainlib.util.BrainUtils;

/**
 * SBL-only implementation of {@link SblBrainHooks}.
 *
 * This class is loaded reflectively by
 * {@code com.carnis.mod.compat.sbl.SmartBrainIntegration} and only when
 * SmartBrainLib is present. It must never be referenced directly from entity
 * classes or from the always-loaded compat package.
 */
public final class SblSmartBrainHooks implements SblBrainHooks {
    @SuppressWarnings({"rawtypes", "unchecked"})
    @Override
    public Brain.Provider<?> createBrainProvider(LivingEntity entity) {
        if (!(entity instanceof SmartBrainOwner)) {
            return null;
        }
        // Raw on purpose: the entity implements SmartBrainOwner only after its
        // mixin is applied at runtime; javac cannot see that interface here.
        return new SmartBrainProvider(entity);
    }

    @SuppressWarnings({"rawtypes", "unchecked"})
    @Override
    public void tickBrain(LivingEntity entity) {
        if (entity instanceof SmartBrainOwner owner) {
            owner.tickBrain(entity);
        }
    }

    @Override
    public void clearAttackTarget(LivingEntity entity) {
        if (entity instanceof SmartBrainOwner && entity.getBrain() != null) {
            BrainUtils.clearMemory(entity, MemoryModuleType.ATTACK_TARGET);
        }
    }
}