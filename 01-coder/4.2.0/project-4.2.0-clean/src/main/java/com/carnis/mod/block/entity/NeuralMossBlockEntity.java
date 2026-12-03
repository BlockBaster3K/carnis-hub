package com.carnis.mod.block.entity;

import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import software.bernie.geckolib.animatable.GeoBlockEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.util.GeckoLibUtil;

/**
 * Нейронный мох — статичный гео-блок (арт 3.18.0, сдача Художника 2026-11-28).
 *
 * <p>Анимаций у блока нет (он «дышит» только свечением), поэтому контроллеры
 * пустые: GeckoLib рендерит `geo/block/neural_moss.geo.json` как есть, а
 * {@code OptionalGlowLayer} дорисовывает cyan-glowmask.
 */
public final class NeuralMossBlockEntity extends BlockEntity implements GeoBlockEntity {
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);

    public NeuralMossBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.NEURAL_MOSS.get(), pos, state);
    }

    @Override public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }

    @Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) { }
}
