package com.carnis.mod.event;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.entity.animal.horse.AbstractHorse;
import net.minecraft.world.entity.boss.enderdragon.EnderDragon;
import net.minecraft.world.entity.boss.wither.WitherBoss;
import net.minecraft.world.entity.Mob;

import java.util.Set;

/** Явный список допустимых ванильных носителей. */
public final class IncubationEvents {
    private static final Set<String> ANIMAL_HOSTS = Set.of(
            "cow", "sheep", "pig", "chicken", "goat", "llama", "trader_llama", "horse",
            "donkey", "mule", "skeleton_horse", "zombie_horse", "fox", "wolf", "cat",
            "ocelot", "parrot", "panda", "polar_bear", "turtle", "frog", "camel", "sniffer",
            "strider", "mooshroom", "rabbit", "bee", "hoglin", "tadpole", "cod", "salmon",
            "pufferfish", "tropical_fish", "squid", "glow_squid", "dolphin", "axolotl"
    );
    private static final Set<String> ORIGINAL_PEACEFUL_HOSTS = Set.of("cow", "sheep", "pig", "chicken", "villager");

    private IncubationEvents() { }

    /**
     * Носители, подлежащие превращению в заражённые версии ({@code InfectionHandler.finish}):
     * «базовая четвёрка» (зомби, скелет, паук/пещерный паук, крипер) и новые мобы,
     * для которых Carnis регистрирует заражённые версии (4.6.3, по аналогии с базовой
     * четвёркой, владелец 2026-12-02): эндермен, слизень, мститель, разбойник, ведьма,
     * призыватель, разоритель. Атрибуты новых типов прописаны в {@code ModEntityEvents},
     * сущности зарегистрированы в {@code ModEntities}.
     */
    public static boolean isHostileHost(LivingEntity entity) {
        EntityType<?> type = entity.getType();
        return type == EntityType.ZOMBIE || type == EntityType.SKELETON
                || type == EntityType.CREEPER || type == EntityType.SPIDER || type == EntityType.CAVE_SPIDER
                || type == EntityType.ENDERMAN || type == EntityType.SLIME
                || type == EntityType.VINDICATOR || type == EntityType.PILLAGER
                || type == EntityType.WITCH || type == EntityType.EVOKER || type == EntityType.RAVAGER;
    }

    /** Тип носителя без проверки текущей стадии: используется при продолжающейся инкубации. */
    public static boolean supportsIncubation(LivingEntity entity) {
        ResourceLocation id = BuiltInRegistries.ENTITY_TYPE.getKey(entity.getType());
        return isHostileHost(entity) || id != null && id.getNamespace().equals("minecraft")
                && (ANIMAL_HOSTS.contains(id.getPath()) || id.getPath().equals("villager"));
    }

    public static boolean hasOwner(LivingEntity entity) {
        return entity instanceof TamableAnimal tame && tame.getOwnerUUID() != null
                || entity instanceof AbstractHorse horse && horse.getOwnerUUID() != null;
    }

    /** Проверка исключительно для начала заражения. */
    public static boolean isEligible(LivingEntity entity) {
        return supportsIncubation(entity) && !hasOwner(entity) && !InfectionHandler.isInfected(entity);
    }

    /**
     * Проверка для заражения «от долгого пребывания на блоках улья» (2026-11-29).
     *
     * <p>Шире, чем {@link #isEligible}: годится любой моб, НЕ принадлежащий
     * Carnis (Namespace ≠ {@code carnis}) — ванильные и чужих модов, включая
     * типы, которые не входят в список инкубируемых. Исключения: мобы улья
     * (по определению), приручённые владельцем (как у щупальца) и боссы
     * (Визер и Дракон — их заражение стоянием сломало бы бой).
     *
     * <p>Для носителей, которых {@link #supportsIncubation} не знает, стадии
     * инкубации тоже тикают (InfectionHandler пропускает их только без метки
     * {@code carnis:environment_infection}), но {@code finish} не превращает
     * их — моб просто разлагается, оставляя останки (RemainsEvents).
     */
    public static boolean isEnvironmentEligible(LivingEntity entity) {
        if (!(entity instanceof Mob) || !entity.isAlive()) return false;
        if (hasOwner(entity)) return false;
        if (entity instanceof WitherBoss || entity instanceof EnderDragon) return false;
        ResourceLocation id = BuiltInRegistries.ENTITY_TYPE.getKey(entity.getType());
        return id != null && !"carnis".equals(id.getNamespace());
    }

    /** Новые не превращающиеся носители; старые мирные виды сохраняют прежнюю механику. */
    public static boolean isNewAnimalHost(LivingEntity entity) {
        ResourceLocation id = BuiltInRegistries.ENTITY_TYPE.getKey(entity.getType());
        return id != null && id.getNamespace().equals("minecraft")
                && ANIMAL_HOSTS.contains(id.getPath()) && !ORIGINAL_PEACEFUL_HOSTS.contains(id.getPath());
    }
}
