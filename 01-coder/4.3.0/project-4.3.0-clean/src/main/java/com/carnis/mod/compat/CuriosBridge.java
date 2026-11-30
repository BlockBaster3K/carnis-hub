package com.carnis.mod.compat;

import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import top.theillusivec4.curios.api.CuriosApi;

import java.util.function.Predicate;

/**
 * Мост к API Curios. Ссылается на типы Curios — загружать этот класс можно
 * только после {@link CuriosSupport#curiosLoaded()}, иначе при отсутствии
 * Curios последует {@code NoClassDefFoundError}. Все вызовы извне должны идти
 * через {@link CuriosSupport#wearing}, который замыкает проверку сам.
 */
public final class CuriosBridge {
    private CuriosBridge() {
    }

    /**
     * Есть ли в любопытном слоте {@code slot} хотя бы один предмет,
     * прошедший {@code test}.
     */
    public static boolean wearing(LivingEntity entity, String slot, Predicate<ItemStack> test) {
        return CuriosApi.getCuriosInventory(entity)
                .map(handler -> handler.getStacksHandler(slot)
                        .map(stacks -> {
                            var inv = stacks.getStacks();
                            for (int i = 0; i < inv.getSlots(); i++) {
                                if (test.test(inv.getStackInSlot(i))) {
                                    return true;
                                }
                            }
                            return false;
                        })
                        .orElse(false))
                .orElse(false);
    }
}
