package com.carnis.mod.economy;

import com.carnis.mod.block.SynapticPylonBlock;
import com.carnis.mod.block.entity.HiveStructureBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

/** Conservative legacy assembly and cascade checks; no chunk/treasury atomicity is implied. */
public final class PylonWorldFence {
    private static final SynapticPylonBlock.Part[] PARTS={SynapticPylonBlock.Part.BASE,SynapticPylonBlock.Part.LOWER,
            SynapticPylonBlock.Part.UPPER,SynapticPylonBlock.Part.CROWN};
    private record Cell(BlockPos pos, BlockState state, HiveStructureBlockEntity entity) { }
    private record Key(ServerLevel level, BlockPos root) { }
    private static final ThreadLocal<Set<Key>> ACTIVE=ThreadLocal.withInitial(HashSet::new);
    private PylonWorldFence() { }
    private static boolean loaded(ServerLevel level, BlockPos pos) {
        return level != null && pos != null && level.isInWorldBounds(pos) && level.hasChunkAt(pos);
    }
    private static boolean unbound(HiveStructureBlockEntity be) {
        return be != null && !be.isRemoved() && be.economicIdentityValid()
                && be.economicHiveId() == null && be.economicInstanceId() == null;
    }
    private static Cell part(ServerLevel level,BlockPos pos,int i,boolean destructionFence) {
        if (!loaded(level,pos) || (destructionFence && !DestructionFence.allowed(level,pos))) return null;
        var state=level.getBlockState(pos);
        if (!state.is(ModBlocks.SYNAPTIC_PYLON.get()) || state.getValue(SynapticPylonBlock.PART) != PARTS[i]
                || !(level.getBlockEntity(pos) instanceof HiveStructureBlockEntity be) || !unbound(be)) return null;
        return new Cell(pos.immutable(),state,be);
    }
    private static boolean sameLegacy(ServerLevel level,Cell c,int i) {
        var now=part(level,c.pos(),i,true);
        return now != null && c.state().equals(now.state()) && c.entity() == now.entity();
    }
    private static boolean emptyLegacy(ServerLevel level,BlockPos pos,BlockState expected) {
        return loaded(level,pos) && level.getWorldBorder().isWithinBounds(pos) && DestructionFence.allowed(level,pos)
                && expected.equals(level.getBlockState(pos)) && expected.isAir() && !expected.hasBlockEntity()
                && level.getBlockEntity(pos) == null;
    }
    /** Item placement is free but may only fill verified empty cells; no rollback after callbacks. */
    public static boolean assembleLegacy(ServerLevel level,BlockPos root) {
        if (!loaded(level,root) || !level.getWorldBorder().isWithinBounds(root)) return false;
        Cell[] accepted=new Cell[4]; accepted[0]=part(level,root,0,true); if (accepted[0] == null) return false;
        BlockState[] before=new BlockState[4];
        for (int i=1;i<4;i++) {
            var p=root.above(i); if (!loaded(level,p)) return false;
            before[i]=level.getBlockState(p); if (!emptyLegacy(level,p,before[i])) return false;
        }
        for (int i=1;i<4;i++) {
            for (int j=0;j<i;j++) if (!sameLegacy(level,accepted[j],j)) return false;
            for (int j=i;j<4;j++) if (!emptyLegacy(level,root.above(j),before[j])) return false;
            var pos=root.above(i);
            if (!level.setBlockAndUpdate(pos,ModBlocks.SYNAPTIC_PYLON.get().defaultBlockState().setValue(SynapticPylonBlock.PART,PARTS[i]))) return false;
            accepted[i]=part(level,pos,i,true); if (accepted[i] == null) return false;
            for (int j=0;j<=i;j++) if (!sameLegacy(level,accepted[j],j)) return false;
            for (int j=i+1;j<4;j++) if (!emptyLegacy(level,root.above(j),before[j])) return false;
        }
        return true;
    }
    /** Only matching unbound legacy pieces may be removed automatically. */
    public static void cascade(ServerLevel level,BlockPos trigger,BlockState old) {
        if (!loaded(level,trigger) || !old.is(ModBlocks.SYNAPTIC_PYLON.get()) || !DestructionFence.allowed(level,trigger)) return;
        var root=trigger.below(old.getValue(SynapticPylonBlock.PART).ordinal());
        var key=new Key(level,root.immutable()); var active=ACTIVE.get(); if (!active.add(key)) return;
        try {
            var triggerState=level.getBlockState(trigger); var triggerEntity=level.getBlockEntity(trigger);
            List<Cell> cells=new ArrayList<>(); List<Integer> indexes=new ArrayList<>();
            for (int i=0;i<4;i++) {
                var pos=root.above(i);
                if (!loaded(level,pos)) return;
                if (pos.equals(trigger)) { if (old.getValue(SynapticPylonBlock.PART) != PARTS[i]) return; continue; }
                var c=part(level,pos,i,true); if (c == null) return; cells.add(c); indexes.add(i);
            }
            for (int i=0;i<cells.size();i++) {
                if (!DestructionFence.allowed(level,trigger) || !triggerState.equals(level.getBlockState(trigger))
                        || triggerEntity != level.getBlockEntity(trigger)) return;
                for (int j=i;j<cells.size();j++) if (!sameLegacy(level,cells.get(j),indexes.get(j))) return;
                var p=cells.get(i).pos();
                if (!level.removeBlock(p,false) || !loaded(level,p) || !level.getBlockState(p).isAir()) return;
            }
        } finally { active.remove(key); if (active.isEmpty()) ACTIVE.remove(); }
    }
    /** Full identity for paid pylons; all-unbound/no-index fallback for genuine legacy pylons. */
    public static boolean auraAllowed(ServerLevel level,BlockPos root) {
        if (!loaded(level,root)) return false;
        try {
            var data=HiveEconomyStore.attachIfInitialized(level);
            if (data != null && data.isWriteFailed()) return false;
            HiveStructureBlockEntity base=null;
            for (int i=0;i<4;i++) {
                var p=root.above(i); if (!DestructionFence.unclaimed(level,p)) return false;
                var state=level.getBlockState(p);
                if (!state.is(ModBlocks.SYNAPTIC_PYLON.get()) || state.getValue(SynapticPylonBlock.PART) != PARTS[i]
                        || !(level.getBlockEntity(p) instanceof HiveStructureBlockEntity be) || be.isRemoved() || !be.economicIdentityValid()) return false;
                if (i==0) base=be;
                else if (data != null && data.block(p.asLong()) != null) return false;
                if (i>0 && (!java.util.Objects.equals(base.economicHiveId(),be.economicHiveId())
                        || !java.util.Objects.equals(base.economicInstanceId(),be.economicInstanceId()))) return false;
            }
            if (base.economicHiveId() == null)
                return base.economicInstanceId() == null && (data == null || data.block(root.asLong()) == null);
            return base.economicInstanceId() != null && SynapticPylonEconomy.binding(level,root) != null;
        } catch (IOException | IllegalStateException failure) { return false; }
    }
}
