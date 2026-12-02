package com.carnis.mod.compat.sbl;

import com.carnis.mod.compat.SmartBrainLibBridge;
import org.objectweb.asm.tree.ClassNode;
import org.spongepowered.asm.mixin.extensibility.IMixinConfigPlugin;
import org.spongepowered.asm.mixin.extensibility.IMixinInfo;

import java.util.List;
import java.util.Set;

/**
 * Вето-плагин миксинов SmartBrainLib: без загруженного smartbrainlib ни один
 * миксин этой конфигурации не применяется, и поведение мода байт-в-байт как
 * в сборке без SBL (совместимость с 3.12.0).
 *
 * В этом классе сознательно НЕТ ссылок на классы SBL — он загружается всегда.
 */
public final class SmartBrainMixinPlugin implements IMixinConfigPlugin {
    @Override
    public void onLoad(String mixinPackage) { }

    @Override
    public boolean shouldApplyMixin(String targetClassName, String mixinClassName) {
        return SmartBrainLibBridge.isSblLoaded();
    }

    @Override
    public String getRefMapperConfig() {
        return null; // Mojang-имена: refmap не нужен
    }

    @Override
    public void acceptTargets(Set<String> myTargets, Set<String> otherTargets) { }

    @Override
    public List<String> getMixins() {
        return null;
    }

    @Override
    public void preApply(String targetClassName, ClassNode targetClass,
                         String mixinClassName, IMixinInfo mixinInfo) { }

    @Override
    public void postApply(String targetClassName, ClassNode targetClass,
                          String mixinClassName, IMixinInfo mixinInfo) { }
}
