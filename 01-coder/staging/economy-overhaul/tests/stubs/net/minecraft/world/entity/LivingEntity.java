package net.minecraft.world.entity;
import net.minecraft.nbt.CompoundTag;
public class LivingEntity extends Entity {
    private final CompoundTag tag = new CompoundTag();
    public boolean hive;
    public Pose pose = Pose.STANDING;
    public boolean isDeadOrDying() { return !alive; }
    public Pose getPose() { return pose; }
    public CompoundTag getPersistentData() { return tag; }
}
