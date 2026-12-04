package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.NeuralMossBlock;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.entity.animal.horse.AbstractHorse;
import java.util.Objects;

/** Draft classification; caller must still prove death, ownership and provenance. */
public final class PreyClassifier {
    public static final TagKey<EntityType<?>> SMALL = tag("economy_small_prey");
    public static final TagKey<EntityType<?>> LARGE = tag("economy_large_prey");
    public static final TagKey<EntityType<?>> EXCLUDED = tag("economy_excluded_prey");
    public enum Reason { ELIGIBLE, NOT_MOB, HIVE, BABY, OWNED, EXCLUDED, AMBIGUOUS_TAGS }
    public record Assessment(Reason reason, PreyYieldPolicy.Size size) {
        public Assessment {
            Objects.requireNonNull(reason);
            if ((reason == Reason.ELIGIBLE) != (size != null)) throw new IllegalArgumentException("invalid classification");
        }
    }
    private PreyClassifier() { }
    private static TagKey<EntityType<?>> tag(String path) {
        return TagKey.create(Registries.ENTITY_TYPE, new ResourceLocation(CarnisMod.MOD_ID, path));
    }
    public static Assessment classify(LivingEntity victim) {
        Objects.requireNonNull(victim);
        if (!(victim instanceof Mob mob)) return new Assessment(Reason.NOT_MOB, null);
        if (NeuralMossBlock.isHive(mob)) return new Assessment(Reason.HIVE, null);
        if (mob.isBaby()) return new Assessment(Reason.BABY, null);
        if (mob instanceof TamableAnimal t && t.isTame() || mob instanceof AbstractHorse h && h.isTamed()
                || mob instanceof OwnableEntity owner && owner.getOwnerUUID() != null)
            return new Assessment(Reason.OWNED, null);
        var type = mob.getType();
        if (type.is(EXCLUDED)) return new Assessment(Reason.EXCLUDED, null);
        boolean small = type.is(SMALL), large = type.is(LARGE);
        if (small && large) return new Assessment(Reason.AMBIGUOUS_TAGS, null);
        return new Assessment(Reason.ELIGIBLE, small ? PreyYieldPolicy.Size.SMALL
                : large ? PreyYieldPolicy.Size.LARGE : PreyYieldPolicy.Size.NORMAL);
    }
}
