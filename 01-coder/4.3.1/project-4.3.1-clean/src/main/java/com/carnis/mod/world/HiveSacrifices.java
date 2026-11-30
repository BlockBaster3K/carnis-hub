package com.carnis.mod.world;

import com.carnis.mod.entity.InfectedCreeperEntity;
import com.carnis.mod.entity.InfectedSkeletonEntity;
import com.carnis.mod.entity.InfectedSpiderEntity;
import com.carnis.mod.entity.InfectedZombieEntity;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraftforge.registries.ForgeRegistries;

/**
 * Жертвы для сборки Амальгамы плоти (решение заказчика 2026-11-29).
 *
 * <p>Амальгама плоти собирается ЛЮБЫМ из путей (слияние у сердца, переваривание
 * в желудочной купели) из четырёх <b>РАЗНЫХ</b> заражённых мобов Улья.
 * «Разные» считаются и по виду, и по варианту боя: ключ уникальности —
 * {@code <entity-type-id>#<комбатный вариант>} (например
 * {@code carnis:infected_zombie#0} и {@code carnis:infected_zombie#1} —
 * два разных заражённых зомби). Четыре одинаковых заражённых зомби Улья
 * не соберут Амальгаму; четыре разных (хотя бы по разным вариантам) — соберут.
 *
 * <p>Под «заражёнными мобами Улья» понимаются четыре заражённых архетипа:
 * заражённый зомби, скелет, крипер и паук (варианты A и B). Прочие члены
 * Улья (страж, личинка, маготы, разумный нерв и т. п.) жертвами сборки
 * не являются.
 */
public final class HiveSacrifices {

    /** Заражённый зомби/скелет/крипер/паук (варианты A и B). */
    public static boolean isInfectedHiveMob(Entity entity) {
        return entity instanceof InfectedZombieEntity
                || entity instanceof InfectedSkeletonEntity
                || entity instanceof InfectedCreeperEntity
                || entity instanceof InfectedSpiderEntity;
    }

    /**
     * Ключ уникальности жертвы: вид + боевой вариант.
     * Для сущностей, не попавших под {@link #isInfectedHiveMob}, вариант считается 0,
     * то есть такие мобы различаются только видом.
     */
    public static String distinctKey(LivingEntity entity) {
        ResourceLocation typeId = ForgeRegistries.ENTITY_TYPES.getKey(entity.getType());
        String type = typeId == null ? "carnis:unknown" : typeId.toString();
        return type + "#" + variantId(entity);
    }

    private static int variantId(LivingEntity entity) {
        if (entity instanceof InfectedZombieEntity infected) return infected.getCombatVariant().id();
        if (entity instanceof InfectedSkeletonEntity infected) return infected.getCombatVariant().id();
        if (entity instanceof InfectedCreeperEntity infected) return infected.getCombatVariant().id();
        if (entity instanceof InfectedSpiderEntity infected) return infected.getCombatVariant().id();
        return 0;
    }

    private HiveSacrifices() {
    }
}
