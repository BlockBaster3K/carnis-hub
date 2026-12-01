package com.carnis.mod.compat;

import net.minecraftforge.fml.ModList;

/**
 * Проверка наличия Curios и общая точка входа для необязательных любопытных
 * проверок. Ни одного импорта классов Curios здесь и ниже по вызовам быть не
 * должно: иначе при отсутствии Curios мод не загружается вовсе.
 *
 * <p>Весь код, трогающий типы Curios, вынесен в {@link CuriosBridge}; сюда
 * можно обращаться безусловно — когда Curios нет, вызов {@code wearing(...)}
 * до {@code CuriosBridge} не доходит (короткое замыкание), и класс
 * {@code CuriosBridge} не загружается.
 */
public final class CuriosSupport {
    private CuriosSupport() {
    }

    /** Установлен ли Curios в этом запуске. */
    public static boolean curiosLoaded() {
        return ModList.get().isLoaded("curios");
    }

    /**
     * Носится ли в любопытном слоте {@code curiosSlot} что-то, прошедшее
     * {@code test}. Если Curios нет — {@code false}.
     */
    public static boolean wearing(net.minecraft.world.entity.LivingEntity entity, String curiosSlot,
                                 java.util.function.Predicate<net.minecraft.world.item.ItemStack> test) {
        return curiosLoaded() && CuriosBridge.wearing(entity, curiosSlot, test);
    }
}
