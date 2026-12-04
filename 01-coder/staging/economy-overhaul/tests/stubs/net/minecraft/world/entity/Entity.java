package net.minecraft.world.entity;
public class Entity {
    public net.minecraft.world.level.Level testLevel;
    public EntityType<?> getType() { return new EntityType<>(); }
    public net.minecraft.world.level.Level level() { return testLevel; }
    public boolean alive = true, removed, hasImpulse;
    public java.util.UUID uuid = java.util.UUID.randomUUID();
    public java.util.UUID getUUID() { return uuid; }
    public void setUUID(java.util.UUID id) { uuid = id; }
    public boolean isAlive() { return alive && !removed; }
    public boolean isRemoved() { return removed; }
    public void discard(){removed=true;alive=false;}
    public double distanceToSqr(Entity other){double x=testPos.x()-other.testPos.x(),y=testPos.y()-other.testPos.y(),z=testPos.z()-other.testPos.z();return x*x+y*y+z*z;}
    public net.minecraft.core.BlockPos testPos = new net.minecraft.core.BlockPos(0,64,0);
    public net.minecraft.core.BlockPos blockPosition() { return testPos; }
    public void moveTo(double x,double y,double z,float yaw,float pitch) { }
    public void setDeltaMovement(double x,double y,double z) { }
}
