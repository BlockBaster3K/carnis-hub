package net.minecraftforge.event.entity;
public class EntityJoinLevelEvent {
 private final net.minecraft.world.entity.Entity entity; private final net.minecraft.world.level.Level level; private final boolean loaded;
 public EntityJoinLevelEvent(net.minecraft.world.entity.Entity e, net.minecraft.world.level.Level l, boolean loaded){entity=e;level=l;this.loaded=loaded;}
 public net.minecraft.world.entity.Entity getEntity(){return entity;}
 public net.minecraft.world.level.Level getLevel(){return level;}
 public boolean loadedFromDisk(){return loaded;}
}
