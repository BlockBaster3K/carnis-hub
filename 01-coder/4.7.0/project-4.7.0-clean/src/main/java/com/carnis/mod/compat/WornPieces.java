package com.carnis.mod.compat;

import com.carnis.mod.item.armor.FleshboundArmorItem;
import com.carnis.mod.item.armor.NeuroArmorItem;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ItemStack;

import java.util.function.Predicate;

/**
 * Где именно носят куски сета.
 *
 * <p>Ванильный слот слева-направо тот же, что и всегда; добавка 3.11.0 —
 * любопытные слоты {@code head} / {@code legs} / {@code feet}. Нагрудник в
 * Curios не переезжает: по решению заказчика он остаётся только в ванильном
 * слоте ({@code curiousSlot == null} для CHEST).
 *
 * <p>Каждый кусок считается один раз: если шлем надет и на голову, и в Curio,
 * позиция шлема засчитана однажды.
 */
public final class WornPieces {
    private WornPieces() {
    }

    /** Любопытный слот для ванильной позиции брони (или {@code null}). */
    public static String curiosSlotFor(EquipmentSlot slot) {
        return switch (slot) {
            case HEAD -> "head";
            case LEGS -> "legs";
            case FEET -> "feet";
            default -> null;
        };
    }

    /** Броня нужного класса и типа надета в этой позиции (ванильно или в Curios)? */
    private static boolean piece(LivingEntity entity, EquipmentSlot vanillaSlot,
                                 Predicate<ItemStack> expected) {
        if (expected.test(entity.getItemBySlot(vanillaSlot))) {
            return true;
        }
        String curio = curiosSlotFor(vanillaSlot);
        return curio != null && CuriosSupport.wearing(entity, curio, expected);
    }

    private static boolean matches(ItemStack stack, Class<? extends ArmorItem> type, ArmorItem.Type expected) {
        return stack.getItem() instanceof ArmorItem armor
                && type.isInstance(armor)
                && armor.getType() == expected;
    }

    public static boolean fleshboundHelmet(LivingEntity entity) {
        return piece(entity, EquipmentSlot.HEAD,
                stack -> matches(stack, FleshboundArmorItem.class, ArmorItem.Type.HELMET));
    }

    public static boolean fleshboundChestplate(LivingEntity entity) {
        return piece(entity, EquipmentSlot.CHEST,
                stack -> matches(stack, FleshboundArmorItem.class, ArmorItem.Type.CHESTPLATE));
    }

    public static boolean fleshboundLeggings(LivingEntity entity) {
        return piece(entity, EquipmentSlot.LEGS,
                stack -> matches(stack, FleshboundArmorItem.class, ArmorItem.Type.LEGGINGS));
    }

    public static boolean fleshboundBoots(LivingEntity entity) {
        return piece(entity, EquipmentSlot.FEET,
                stack -> matches(stack, FleshboundArmorItem.class, ArmorItem.Type.BOOTS));
    }

    /** Полный плотевой комплект: шлем+нагрудник+поножи+ботинки, любым допустимым образом. */
    public static boolean fleshboundFullSet(LivingEntity entity) {
        return fleshboundHelmet(entity) && fleshboundChestplate(entity)
                && fleshboundLeggings(entity) && fleshboundBoots(entity);
    }

    public static boolean neuroHelmet(LivingEntity entity) {
        return piece(entity, EquipmentSlot.HEAD,
                stack -> matches(stack, NeuroArmorItem.class, ArmorItem.Type.HELMET));
    }

    public static boolean neuroChestplate(LivingEntity entity) {
        return piece(entity, EquipmentSlot.CHEST,
                stack -> matches(stack, NeuroArmorItem.class, ArmorItem.Type.CHESTPLATE));
    }

    public static boolean neuroLeggings(LivingEntity entity) {
        return piece(entity, EquipmentSlot.LEGS,
                stack -> matches(stack, NeuroArmorItem.class, ArmorItem.Type.LEGGINGS));
    }

    public static boolean neuroBoots(LivingEntity entity) {
        return piece(entity, EquipmentSlot.FEET,
                stack -> matches(stack, NeuroArmorItem.class, ArmorItem.Type.BOOTS));
    }

    /** Симбиотическая пара (нагрудник + поножи) из нейро-резонаторной линейки. */
    public static boolean neuroSymbioticPair(LivingEntity entity) {
        return neuroChestplate(entity) && neuroLeggings(entity);
    }

    /** Сколько кусков нейро-резонаторного сета носится (0–4). */
    public static int neuroPieces(LivingEntity entity) {
        int count = 0;
        if (neuroHelmet(entity)) count++;
        if (neuroChestplate(entity)) count++;
        if (neuroLeggings(entity)) count++;
        if (neuroBoots(entity)) count++;
        return count;
    }

    public static boolean neuroFullSet(LivingEntity entity) {
        return neuroPieces(entity) == 4;
    }
}
