package com.carnis.mod.block;

import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;

/** Local shape checks; never flood-fill neighbours or force-load chunks. */
public final class HiveMultipart {
    private HiveMultipart() { }
    private static boolean loaded(ServerLevel level, BlockPos p) {
        return !level.isOutsideBuildHeight(p) && level.hasChunkAt(p);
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
        for (int i = 0; i < 3; i++) {
            BlockPos part = top.below(i);
            if (!part.equals(removed)) level.removeBlock(part, false);
        }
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
    private static void removeShells(ServerLevel level, BlockPos core, BlockPos skip) {
        for (int dx : new int[]{-1, 1}) for (int dz : new int[]{-1, 1}) {
            BlockPos p = core.offset(dx, 0, dz);
            if (!p.equals(skip) && level.getBlockState(p).is(ModBlocks.NERVE_DOME_SHELL.get()))
                level.removeBlock(p, false);
        }
    }
    public static void domeCoreRemoved(ServerLevel level, BlockPos core) {
        if (completeDome(level, core, null)) removeShells(level, core, null);
    }
    public static void domeShellRemoved(ServerLevel level, BlockPos shell, BlockState old, BlockState next) {
        if (!old.is(ModBlocks.NERVE_DOME_SHELL.get()) || old.is(next.getBlock())) return;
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
        level.removeBlock(core, false); // invokes the organ's normal onRemove
        removeShells(level, core, shell);
    }
    public static void whipRemoved(ServerLevel level, BlockPos pos, BlockState old, BlockState next) {
        if (old.is(next.getBlock())) return;
        boolean base = old.is(ModBlocks.THORN_WHIP.get());
        if (!base && !old.is(ModBlocks.THORN_WHIP_TIP.get())) return;
        BlockPos other = base ? pos.above() : pos.below();
        if (!loaded(level, other)) return;
        BlockState part = level.getBlockState(other);
        if (base ? part.is(ModBlocks.THORN_WHIP_TIP.get()) : part.is(ModBlocks.THORN_WHIP.get()))
            level.removeBlock(other, false);
    }
}
