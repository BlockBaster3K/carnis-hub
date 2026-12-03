package com.carnis.mod.client.model;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.SecondWaveInfectedEntity;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.registries.ForgeRegistries;
import software.bernie.geckolib.model.GeoModel;

/**
 * Единая гео-модель волны 2: пути собираются из registry-имени сущности.
 * Все 14 моделей лежат по стандартным путям geo/entity/<id>.geo.json и т.д.,
 * поэтому отдельных классов-моделей не требуется.
 */
public final class SecondWaveInfectedModel<T extends SecondWaveInfectedEntity> extends GeoModel<T> {
    @Override
    public ResourceLocation getModelResource(T entity) {
        return resource(entity, "geo/entity/%s.geo.json");
    }

    @Override
    public ResourceLocation getTextureResource(T entity) {
        return resource(entity, "textures/entity/%s.png");
    }

    @Override
    public ResourceLocation getAnimationResource(T entity) {
        return resource(entity, "animations/entity/%s.animation.json");
    }

    private static ResourceLocation resource(SecondWaveInfectedEntity entity, String pattern) {
        ResourceLocation key = ForgeRegistries.ENTITY_TYPES.getKey(entity.getType());
        String path = key != null ? key.getPath() : "infected_zombie";
        return new ResourceLocation(CarnisMod.MOD_ID, String.format(pattern, path));
    }
}
