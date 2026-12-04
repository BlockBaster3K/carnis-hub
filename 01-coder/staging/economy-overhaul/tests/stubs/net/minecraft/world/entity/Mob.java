package net.minecraft.world.entity;
public class Mob extends LivingEntity {
    public void setPersistenceRequired() { }
    public boolean baby;
    public final EntityType<Mob> testType = new EntityType<>();
    public boolean isBaby() { return baby; }
    public EntityType<?> getType() { return testType; }
}
