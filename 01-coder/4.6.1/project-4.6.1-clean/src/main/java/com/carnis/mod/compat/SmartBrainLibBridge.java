package com.carnis.mod.compat;

import net.minecraftforge.fml.ModList;

/**
 * Мост к SmartBrainLib без ссылок на типы SBL — можно безопасно
 * загружать всегда. Содержимое SBL живёт только в
 * {@code com.carnis.mod.mixin} и применяется вето-плагином
 * {@code SmartBrainMixinPlugin} при наличии smartbrainlib в игре.
 *
 * Без SBL мод ведёт себя как в 3.12.0.
 */
public final class SmartBrainLibBridge {
    private SmartBrainLibBridge() { }

    public static boolean isSblLoaded() {
        try {
            return ModList.get() != null && ModList.get().isLoaded("smartbrainlib");
        } catch (Throwable ignored) {
            return false;
        }
    }
}
