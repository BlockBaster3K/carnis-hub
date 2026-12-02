package com.carnis.mod.item.armor;

import com.carnis.mod.client.renderer.FleshboundArmorRenderer;
import com.carnis.mod.init.ModArmorMaterials;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ArmorItem;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.extensions.common.IClientItemExtensions;
import software.bernie.geckolib.animatable.GeoItem;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.util.GeckoLibUtil;

import java.util.function.Consumer;

/**
 * Плотевая броня (задача броня 3.10.0).
 *
 * <p>Четыре части комплекта: шлем, нагрудник, поножи, ботинки. Полный сет
 * даёт владельцу проход сквозь тело улья — тем же механизмом, что и у
 * заражённых мобов (см. {@code HiveBody#mayPhase}). Без полного сета броня
 * остаётся просто прочной кожей.
 */
public class FleshboundArmorItem extends ArmorItem implements GeoItem {
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);

    public FleshboundArmorItem(Type type, Properties properties) {
        super(ModArmorMaterials.FLESHBOUND, type, properties);
    }

    @Override public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }

    @Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) { }

    /**
     * Полный комплект — в любых допустимых слотах.
     *
     * <p>С 3.11.0: шлем, поножи и ботинки считаются и из любопытных слотов
     * Curios ({@code head} / {@code legs} / {@code feet}), нагрудник — только
     * из ванильного CHEST (решение заказчика 2026-11-28: chest в Curios не
     * переезжает). Без Curios логика работает ровно как в 3.10.x.
     */
    public static boolean isFullSet(LivingEntity entity) {
        return com.carnis.mod.compat.WornPieces.fleshboundFullSet(entity);
    }

    @Override public void initializeClient(Consumer<IClientItemExtensions> consumer) {
        consumer.accept(new IClientItemExtensions() {
            private FleshboundArmorRenderer renderer;
            @Override public HumanoidModel<?> getHumanoidArmorModel(LivingEntity entity, ItemStack stack,
                    EquipmentSlot slot, HumanoidModel<?> original) {
                if (renderer == null) renderer = new FleshboundArmorRenderer();
                renderer.prepForRender(entity, stack, slot, original);
                return renderer;
            }
        });
    }
}
