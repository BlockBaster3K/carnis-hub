package com.carnis.mod.item;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import org.jetbrains.annotations.Nullable;

import java.util.List;

/**
 * Light neural headset that interferes with the Hive’s pressure on the carrier’s mind.
 * Wears in the Curios {@code head} slot; 25% of infectious exposure is scrubbed while worn.
 */
public final class NeuroHelmetItem extends Item {
    public NeuroHelmetItem(Properties properties) {
        super(properties);
    }

    @Override
    public void appendHoverText(ItemStack stack, @Nullable Level level, List<Component> tooltip, TooltipFlag flag) {
        super.appendHoverText(stack, level, tooltip, flag);
        tooltip.add(Component.translatable("tooltip.carnis.neuro_helmet").withStyle(ChatFormatting.GRAY));
    }
}
