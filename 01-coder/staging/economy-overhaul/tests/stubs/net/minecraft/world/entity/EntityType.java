package net.minecraft.world.entity;
public class EntityType<T> {
    public static final EntityType<?> ALLAY=new EntityType<>(), VEX=new EntityType<>(), WARDEN=new EntityType<>(), ELDER_GUARDIAN=new EntityType<>(), IRON_GOLEM=new EntityType<>(), SNOW_GOLEM=new EntityType<>(), TRADER_LLAMA=new EntityType<>();
    public final java.util.Set<net.minecraft.tags.TagKey<EntityType<?>>> tags = new java.util.HashSet<>();
    public boolean is(net.minecraft.tags.TagKey<EntityType<?>> tag) { return tags.contains(tag); }
}
