package com.carnis.mod.block;

import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.economy.DestructionFence;
import com.carnis.mod.block.entity.NerveDomeCoreBlockEntity;
import com.carnis.mod.block.entity.SentinelBeaconBlockEntity;
import com.carnis.mod.block.entity.ThornWhipBlockEntity;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;

/** Local shape checks; never flood-fill neighbours or force-load chunks. */
public final class HiveMultipart {
    private HiveMultipart() { }
    private static boolean loaded(ServerLevel level, BlockPos p) {
        return !level.isOutsideBuildHeight(p) && level.hasChunkAt(p);
    }

    /** Geometry only: this does not establish ownership or block-entity provenance. */
    public static boolean domeFunctional(ServerLevel level, BlockPos core) {
        if (!DestructionFence.unclaimed(level,core) || !level.getBlockState(core).is(ModBlocks.NERVE_DOME_CORE.get())) return false;
        for (int dx:new int[]{-1,1}) for (int dz:new int[]{-1,1}) {
            var shell=core.offset(dx,0,dz);
            if (!DestructionFence.unclaimed(level,shell) || !level.getBlockState(shell).is(ModBlocks.NERVE_DOME_SHELL.get())) return false;
        }
        return true;
    }
    public static boolean spireFunctional(ServerLevel level, BlockPos top) {
        return DestructionFence.unclaimed(level,top) && level.getBlockState(top).is(ModBlocks.SENTINEL_SPIRE.get())
                && DestructionFence.unclaimed(level,top.below()) && level.getBlockState(top.below()).is(ModBlocks.SPIRE_FLESH.get())
                && DestructionFence.unclaimed(level,top.below(2)) && level.getBlockState(top.below(2)).is(ModBlocks.SPIRE_FLESH.get());
    }
    public static boolean whipFunctional(ServerLevel level, BlockPos base) {
        return DestructionFence.unclaimed(level,base) && level.getBlockState(base).is(ModBlocks.THORN_WHIP.get())
                && DestructionFence.unclaimed(level,base.above()) && level.getBlockState(base.above()).is(ModBlocks.THORN_WHIP_TIP.get());
    }
    private record Key(ServerLevel level, BlockPos anchor, String kind) { }
    private record Cell(BlockPos pos, BlockState state, Object entity) { }
    private static final ThreadLocal<Set<Key>> ACTIVE = ThreadLocal.withInitial(HashSet::new);
    private static boolean enter(Key key) { return ACTIVE.get().add(key); }
    private static void leave(Key key) {
        var active=ACTIVE.get(); active.remove(key); if (active.isEmpty()) ACTIVE.remove();
    }
    /** Entity-bearing targets must be recognisable unbound legacy organs, not just unindexed. */
    private static boolean legacyEntity(BlockState state, Object entity) {
        if (state.is(ModBlocks.NERVE_DOME_CORE.get()))
            return entity instanceof NerveDomeCoreBlockEntity e && !e.isRemoved() && e.economicIdentityValid()
                    && e.economicHiveId() == null && e.economicInstanceId() == null;
        if (state.is(ModBlocks.SENTINEL_SPIRE.get()))
            return entity instanceof SentinelBeaconBlockEntity e && !e.isRemoved() && e.economicIdentityValid()
                    && e.economicHiveId() == null && e.economicInstanceId() == null;
        if (state.is(ModBlocks.THORN_WHIP.get()))
            return entity instanceof ThornWhipBlockEntity e && !e.isRemoved() && e.economicIdentityValid()
                    && e.economicHiveId() == null && e.economicInstanceId() == null;
        return !state.hasBlockEntity() && entity == null;
    }
    private static Cell capture(ServerLevel level, BlockPos pos) {
        if (!loaded(level,pos) || !DestructionFence.allowed(level,pos)) return null;
        var state=level.getBlockState(pos); var entity=level.getBlockEntity(pos);
        return legacyEntity(state,entity) ? new Cell(pos.immutable(),state,entity) : null;
    }
    private static boolean intact(ServerLevel level, Cell cell) {
        return cell != null && loaded(level,cell.pos()) && DestructionFence.allowed(level,cell.pos())
                && cell.state().equals(level.getBlockState(cell.pos())) && cell.entity() == level.getBlockEntity(cell.pos())
                && legacyEntity(cell.state(),cell.entity());
    }
    /** Revalidate the entire remaining footprint immediately before every removal. */
    private static void removeCaptured(ServerLevel level, List<Cell> cells, BlockPos trigger,
                                       java.util.function.BooleanSupplier geometry) {
        var triggerState=level.getBlockState(trigger); var triggerEntity=level.getBlockEntity(trigger);
        for (int i=0; i<cells.size(); i++) {
            if (!DestructionFence.allowed(level,trigger) || !triggerState.equals(level.getBlockState(trigger))
                    || triggerEntity != level.getBlockEntity(trigger) || !geometry.getAsBoolean()) return;
            for (int j=i; j<cells.size(); j++) if (!intact(level,cells.get(j))) return;
            Cell cell=cells.get(i);
            if (!level.removeBlock(cell.pos(),false) || !loaded(level,cell.pos()) || !level.getBlockState(cell.pos()).isAir()) return;
        }
    }

    /** Remove a complete three-part spire only; ambiguous old fragments are left alone. */
    public static void spireRemoved(ServerLevel level, BlockPos removed, BlockState old, BlockState next) {
        if (old.is(next.getBlock())) return;
        BlockPos top;
        if (old.is(ModBlocks.SENTINEL_SPIRE.get())) top = removed;
        else if (old.is(ModBlocks.SPIRE_FLESH.get())) {
            if (loaded(level, removed.above()) && level.getBlockState(removed.above()).is(ModBlocks.SENTINEL_SPIRE.get()))
                top = removed.above();
            else if (loaded(level, removed.above(2)) && level.getBlockState(removed.above(2)).is(ModBlocks.SENTINEL_SPIRE.get()))
                top = removed.above(2);
            else return;
        } else return;
        for (int i = 0; i < 3; i++) {
            BlockPos part = top.below(i);
            if (!loaded(level, part)) return;
            BlockState state = part.equals(removed) ? old : level.getBlockState(part);
            if (i == 0 ? !state.is(ModBlocks.SENTINEL_SPIRE.get()) : !state.is(ModBlocks.SPIRE_FLESH.get())) return;
        }
        // An extra identical trunk beneath makes the old structure ambiguous.
        BlockPos below = top.below(3);
        if (!level.isOutsideBuildHeight(below)
                && (!loaded(level, below) || level.getBlockState(below).is(ModBlocks.SPIRE_FLESH.get()))) return;
        var key=new Key(level,top.immutable(),"spire"); if (!enter(key)) return;
        try {
            if (!DestructionFence.allowed(level,removed)) return;
            List<Cell> cells=new ArrayList<>();
            for (int i=0; i<3; i++) {
                BlockPos part=top.below(i); if (part.equals(removed)) continue;
                Cell cell=capture(level,part); if (cell == null) return; cells.add(cell);
            }
            var lower=top.below(3); var lowerState=loaded(level,lower) ? level.getBlockState(lower) : null;
            removeCaptured(level,cells,removed,() -> level.isOutsideBuildHeight(lower)
                    || loaded(level,lower) && lowerState != null && lowerState.equals(level.getBlockState(lower))
                    && !lowerState.is(ModBlocks.SPIRE_FLESH.get()));
        } finally { leave(key); }
    }

    /** Count other possible cores before deleting a shell; overlapping domes must remain separate. */
    private static int otherCores(ServerLevel level, BlockPos shell, BlockPos ignored) {
        int count = 0;
        for (int dx : new int[]{-1, 1}) for (int dz : new int[]{-1, 1}) {
            BlockPos p = shell.offset(dx, 0, dz);
            if (!loaded(level, p)) return -1;
            if (!p.equals(ignored) && level.getBlockState(p).is(ModBlocks.NERVE_DOME_CORE.get())) count++;
        }
        return count;
    }
    private static boolean completeDome(ServerLevel level, BlockPos core, BlockPos removedShell) {
        for (int dx : new int[]{-1, 1}) for (int dz : new int[]{-1, 1}) {
            BlockPos shell = core.offset(dx, 0, dz);
            if (!loaded(level, shell) || (!shell.equals(removedShell)
                    && !level.getBlockState(shell).is(ModBlocks.NERVE_DOME_SHELL.get()))
                    || otherCores(level, shell, core) != 0) return false;
        }
        return true;
    }
    private static List<Cell> captureShells(ServerLevel level, BlockPos core, BlockPos skip) {
        List<Cell> cells=new ArrayList<>();
        for (int dx : new int[]{-1,1}) for (int dz : new int[]{-1,1}) {
            BlockPos shell=core.offset(dx,0,dz); if (shell.equals(skip)) continue;
            if (otherCores(level,shell,core) != 0) return null;
            Cell cell=capture(level,shell);
            if (cell == null || !cell.state().is(ModBlocks.NERVE_DOME_SHELL.get())) return null;
            cells.add(cell);
        }
        return cells;
    }
    public static void domeCoreRemoved(ServerLevel level, BlockPos core) {
        var key=new Key(level,core.immutable(),"dome"); if (!enter(key)) return;
        try {
            if (!DestructionFence.allowed(level,core) || level.getBlockState(core).is(ModBlocks.NERVE_DOME_CORE.get())
                    || !completeDome(level,core,null)) return;
            var cells=captureShells(level,core,null); if (cells == null) return;
            removeDomeShells(level,core,cells,core,level.getBlockState(core),level.getBlockEntity(core));
        } finally { leave(key); }
    }
    private static void removeDomeShells(ServerLevel level, BlockPos core, List<Cell> cells, BlockPos trigger,
                                         BlockState coreState, Object coreEntity) {
        var triggerState=level.getBlockState(trigger); var triggerEntity=level.getBlockEntity(trigger);
        for (int i=0; i<cells.size(); i++) {
            if (!DestructionFence.allowed(level,trigger) || !loaded(level,core)
                    || !coreState.equals(level.getBlockState(core)) || coreEntity != level.getBlockEntity(core)
                    || !triggerState.equals(level.getBlockState(trigger)) || triggerEntity != level.getBlockEntity(trigger)
                    || level.getBlockState(core).is(ModBlocks.NERVE_DOME_CORE.get())) return;
            for (int j=i; j<cells.size(); j++)
                if (!intact(level,cells.get(j)) || otherCores(level,cells.get(j).pos(),core) != 0) return;
            var cell=cells.get(i);
            if (!level.removeBlock(cell.pos(),false) || !loaded(level,cell.pos()) || !level.getBlockState(cell.pos()).isAir()) return;
        }
    }
    public static void domeShellRemoved(ServerLevel level, BlockPos shell, BlockState old, BlockState next) {
        if (!old.is(ModBlocks.NERVE_DOME_SHELL.get()) || old.is(next.getBlock()) || !DestructionFence.allowed(level,shell)) return;
        BlockPos core = null;
        for (int dx : new int[]{-1, 1}) for (int dz : new int[]{-1, 1}) {
            BlockPos p = shell.offset(dx, 0, dz);
            if (!loaded(level, p)) return;
            if (level.getBlockState(p).is(ModBlocks.NERVE_DOME_CORE.get())) {
                if (core != null) return;
                core = p;
            }
        }
        if (core == null || !completeDome(level, core, shell)) return;
        var key=new Key(level,core.immutable(),"dome"); if (!enter(key)) return;
        try {
            var triggerState=level.getBlockState(shell); var triggerEntity=level.getBlockEntity(shell);
            Cell coreCell=capture(level,core); var cells=captureShells(level,core,shell);
            if (coreCell == null || cells == null || !intact(level,coreCell)) return;
            for (Cell cell:cells) if (!intact(level,cell)) return;
            if (!DestructionFence.allowed(level,shell) || !level.removeBlock(core,false)
                    || !loaded(level,core) || !level.getBlockState(core).isAir()
                    || !triggerState.equals(level.getBlockState(shell)) || triggerEntity != level.getBlockEntity(shell)) return;
            removeDomeShells(level,core,cells,shell,level.getBlockState(core),level.getBlockEntity(core));
        } finally { leave(key); }
    }
    public static void whipRemoved(ServerLevel level, BlockPos pos, BlockState old, BlockState next) {
        if (old.is(next.getBlock())) return;
        boolean base = old.is(ModBlocks.THORN_WHIP.get());
        if (!base && !old.is(ModBlocks.THORN_WHIP_TIP.get())) return;
        BlockPos other = base ? pos.above() : pos.below();
        if (!loaded(level, other)) return;
        BlockState part = level.getBlockState(other);
        if (!(base ? part.is(ModBlocks.THORN_WHIP_TIP.get()) : part.is(ModBlocks.THORN_WHIP.get()))) return;
        var key=new Key(level,(base ? pos : other).immutable(),"whip"); if (!enter(key)) return;
        try {
            if (!DestructionFence.allowed(level,pos)) return;
            var cell=capture(level,other); if (cell != null) removeCaptured(level,List.of(cell),pos,() -> true);
        } finally { leave(key); }
    }
}
