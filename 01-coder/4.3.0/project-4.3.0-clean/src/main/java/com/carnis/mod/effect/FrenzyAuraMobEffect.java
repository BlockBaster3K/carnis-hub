package com.carnis.mod.effect;

import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;

/**
 * Аура Нервного Кукловода: +25% скорости и урона, пока действует.
 * Накладывается {@code HiveFrenzyAuraGoal} на членов Улья в радиусе 16 блоков и
 * обновляется каждые 10–20 тиков; истекает сама. Цвет Р-3 (#FF5C39).
 */
public final class FrenzyAuraMobEffect extends MobEffect {
    public FrenzyAuraMobEffect() {
        super(MobEffectCategory.BENEFICIAL, 0xFF5C39);
        addAttributeModifier(Attributes.MOVEMENT_SPEED, "1622f7d3-2ed4-4cd3-9f86-5999314dbc31", 0.25D,
                AttributeModifier.Operation.MULTIPLY_TOTAL);
        addAttributeModifier(Attributes.ATTACK_DAMAGE, "df7d9de8-cced-4365-9732-67780013a5f0", 0.25D,
                AttributeModifier.Operation.MULTIPLY_TOTAL);
    }
}
