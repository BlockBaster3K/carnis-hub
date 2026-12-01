package com.carnis.mod.compat;

import com.carnis.mod.init.ModItems;
import net.minecraft.world.entity.LivingEntity;

/**
 * Infection filtering and burn protection from the field accessories.
 * Everything here goes through {@link CuriosSupport}, so this class is safe
 * to load when Curios is not installed: all checks simply return the neutral value.
 */
public final class AccessoryFilters {
    private AccessoryFilters() {
    }

    /**
     * Multiplier for all infectious exposure, combining filters worn in the
     * Curios {@code head} slot. 1.0 means no protection, ~0.15 is the practical floor.
     */
    public static float infectionMultiplier(LivingEntity entity) {
        float multiplier = 1.0F;
        if (CuriosSupport.wearing(entity, "head",
                stack -> stack.is(ModItems.RESPIRATOR.get()))) {
            multiplier -= 0.60F;
        }
        if (CuriosSupport.wearing(entity, "head",
                stack -> stack.is(ModItems.NEURO_HELMET.get()))) {
            multiplier -= 0.25F;
        }
        return Math.max(0.15F, multiplier);
    }

    /** True when the Curios {@code back} slot carries a flame tank. */
    public static boolean grantsFireImmunity(LivingEntity entity) {
        return CuriosSupport.wearing(entity, "back",
                stack -> stack.is(ModItems.FLAME_TANK.get()));
    }
}
