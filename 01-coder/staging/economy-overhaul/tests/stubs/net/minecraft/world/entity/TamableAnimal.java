package net.minecraft.world.entity;
public class TamableAnimal extends Mob { public boolean tame; public java.util.UUID owner; public java.util.UUID getOwnerUUID(){return owner;} public boolean isTame() { return tame; } }
