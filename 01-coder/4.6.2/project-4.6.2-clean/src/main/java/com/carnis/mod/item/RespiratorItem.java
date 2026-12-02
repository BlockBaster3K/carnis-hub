package com.carnis.mod.item;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * Field filter for spores and airborne pathogens. Wears in the Curios {@code head}
 * slot (or in hand); filters 60% of infectious exposure while worn in Curios.
 * Stackable is disabled: it is equipment, not a consumable.
 */
public final class RespiratorItem extends Item {
    public RespiratorItem(Properties properties) {
        super(properties);
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> tooltip, TooltipFlag flag) {
        super.appendHoverText(stack, level, tooltip, flag);
        tooltip.add(Component.translatable("tooltip.carnis.respirator").withStyle(ChatFormatting.GRAY));
    }
}
