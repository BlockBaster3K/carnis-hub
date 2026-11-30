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
        addAttributeModifier(Attributes.MOVEMENT_SPEED, "carnis:frenzy_aura_speed", 0.25D,
                AttributeModifier.Operation.MULTIPLY_TOTAL);
        addAttributeModifier(Attributes.ATTACK_DAMAGE, "carnis:frenzy_aura_damage", 0.25D,
                AttributeModifier.Operation.MULTIPLY_TOTAL);
    }
}
