package com.carnis.mod.fluid;

import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.init.ModDamageTypes;
import com.carnis.mod.init.ModFluids;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;

public final class GastricAcidBlock extends LiquidBlock {
    public GastricAcidBlock(BlockBehaviour.Properties properties) { super(ModFluids.GASTRIC_ACID_SOURCE, properties); }

    @Override
    public void entityInside(BlockState state, Level level, BlockPos pos, Entity entity) {
        super.entityInside(state, level, pos, entity);
        if (!(level instanceof ServerLevel server) || !(entity instanceof LivingEntity living)
                || !living.isAlive() || living.isSpectator()) return;
        // Себе желудочный сок не вредит: члены Улья идут по нему свободно (решение заказчика 2026-11-29).
        if (com.carnis.mod.block.NeuralMossBlock.isHive(living)) return;
        if (living.tickCount % 20 != 0) return;
        float damage = CarnisConfig.SERVER.gastricAcidDamage.get().floatValue();
        if (damage > 0.0F) living.hurt(ModDamageTypes.gastricAcid(server), damage);
        living.addEffect(new MobEffectInstance(MobEffects.CONFUSION, 60, 0));
        if (living.tickCount % 60 == 0) {
            living.addEffect(new MobEffectInstance(MobEffects.HUNGER, 80, 0));
        }
    }
}
