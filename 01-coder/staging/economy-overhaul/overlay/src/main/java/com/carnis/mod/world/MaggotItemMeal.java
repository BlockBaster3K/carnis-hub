package com.carnis.mod.world;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.ecology.MaggotForaging;
import com.carnis.mod.entity.BiomassMaggotEntity;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.Set;
import java.util.UUID;

/** A single best-effort meal, not an economic receipt or provenance for item drops. */
public final class MaggotItemMeal {
    private static final Set<Object> ACTIVE = Collections.newSetFromMap(new IdentityHashMap<>());
    private static final double MAX_DISTANCE_SQR = 1.7D;
    public static final class Snapshot {
        private final ServerLevel level; private final BiomassMaggotEntity eater; private final ItemEntity item;
        private final UUID eaterId,itemId; private final ItemStack original,copy; private final int fed;
        private Snapshot(ServerLevel level,BiomassMaggotEntity eater,ItemEntity item,ItemStack original,int fed) {
            this.level=level;this.eater=eater;this.item=item;this.eaterId=eater.getUUID();this.itemId=item.getUUID();
            this.original=original;this.copy=original.copy();this.fed=fed;
        }
    }
    private MaggotItemMeal() { }
    private static boolean actor(ServerLevel level,BiomassMaggotEntity eater,UUID id) {
        return eater != null && eater.isAlive() && !eater.isRemoved() && eater.level()==level
                && id.equals(eater.getUUID()) && level.getEntity(id)==eater && level.hasChunkAt(eater.blockPosition());
    }
    private static boolean item(ServerLevel level,ItemEntity item,UUID id) {
        return item != null && item.isAlive() && !item.isRemoved() && item.level()==level
                && id.equals(item.getUUID()) && level.getEntity(id)==item && level.hasChunkAt(item.blockPosition());
    }
    public static Snapshot capture(ServerLevel level,BiomassMaggotEntity eater,ItemEntity item) {
        if(level==null || eater==null || item==null || ACTIVE.contains(eater) || ACTIVE.contains(item)
                || !actor(level,eater,eater.getUUID()) || !item(level,item,item.getUUID())
                || eater.distanceToSqr(item)>MAX_DISTANCE_SQR) return null;
        var stack=item.getItem();int fed=eater.getPersistentData().getInt(BiomassMaggotEntity.FED_COUNT);
        if(stack==null || stack.isEmpty() || fed<0 || !MaggotForaging.isEdibleMeat(stack))return null;
        return new Snapshot(level,eater,item,stack,fed);
    }
    private static boolean before(Snapshot s) {
        return actor(s.level,s.eater,s.eaterId) && item(s.level,s.item,s.itemId)
                && s.eater.distanceToSqr(s.item)<=MAX_DISTANCE_SQR
                && s.eater.getPersistentData().getInt(BiomassMaggotEntity.FED_COUNT)==s.fed
                && s.item.getItem()==s.original && s.original.getCount()==s.copy.getCount()
                && ItemStack.isSameItemSameTags(s.original,s.copy) && MaggotForaging.isEdibleMeat(s.original);
    }
    /** Call only after the caller's mobGriefing event. Never retry an ambiguous mutation. */
    public static boolean consume(Snapshot s) {
        if(s==null || ACTIVE.contains(s.eater) || ACTIVE.contains(s.item))return false;
        ACTIVE.add(s.eater);ACTIVE.add(s.item);
        try {
            if (!before(s)) return false;
            var next=s.copy.copy();next.shrink(1);
            ItemStack applied=next.copy();
            if(next.isEmpty()) s.item.discard(); else s.item.setItem(applied);
            var observed=s.level.getEntity(s.itemId);
            boolean itemResult=next.isEmpty()
                    ? s.item.isRemoved() && s.item.level()==s.level && s.itemId.equals(s.item.getUUID()) && (observed==null || observed==s.item)
                    : item(s.level,s.item,s.itemId) && s.item.getItem()==applied && s.item.getItem().getCount()==next.getCount()
                        && ItemStack.isSameItemSameTags(s.item.getItem(),next)
                        && s.eater.distanceToSqr(s.item)<=MAX_DISTANCE_SQR;
            if(!itemResult || !actor(s.level,s.eater,s.eaterId) || s.eater.distanceToSqr(s.item)>MAX_DISTANCE_SQR
                    || s.eater.getPersistentData().getInt(BiomassMaggotEntity.FED_COUNT)!=s.fed) {
                CarnisMod.LOGGER.info("[CarnisEconomy] event=maggot_meal_uncertain eater={} item={} world_save_atomic=false",s.eaterId,s.itemId);
                return false;
            }
            s.eater.getPersistentData().putInt(BiomassMaggotEntity.FED_COUNT,s.fed==Integer.MAX_VALUE ? s.fed : s.fed+1);
            return true;
        } catch(RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=maggot_meal_uncertain eater={} item={} reason={} world_save_atomic=false",s.eaterId,s.itemId,failure.toString());
            return false;
        } finally { ACTIVE.remove(s.eater);ACTIVE.remove(s.item); }
    }
}
