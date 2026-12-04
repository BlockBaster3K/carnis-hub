package com.carnis.mod.world;

import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.Map;

/** Best-effort same-tick block rollback. Does not undo arbitrary mod callbacks or disk saves. */
public final class PromotionWorldChanges {
    private record Before(BlockState state, CompoundTag data) { }
    private final ServerLevel level;
    private final Map<BlockPos, Before> before = new LinkedHashMap<>();
    public PromotionWorldChanges(ServerLevel level) { this.level = level; }
    /** Capture also unchanged cells that another step may subsequently replace. */
    public boolean capture(BlockPos pos) {
        if (!level.hasChunkAt(pos) || level.isOutsideBuildHeight(pos)) return false;
        BlockPos key = pos.immutable();
        if (before.containsKey(key)) return true;
        BlockState old = level.getBlockState(key);
        BlockEntity be = level.getBlockEntity(key);
        if (old.hasBlockEntity() && (be == null || be.isRemoved())) return false;
        before.put(key, new Before(old, be == null ? null : be.saveWithoutMetadata()));
        return true;
    }
    /** Check that a pre-captured cell and its BE have not changed since capture. */
    public boolean unchanged(BlockPos pos) {
        Before old = before.get(pos);
        if (old == null) return false;
        try {
            if (!level.hasChunkAt(pos) || level.isOutsideBuildHeight(pos) || !level.getBlockState(pos).equals(old.state())) return false;
            BlockEntity be = level.getBlockEntity(pos);
            return old.data() == null ? be == null : be != null && !be.isRemoved()
                    && be.saveWithoutMetadata().equals(old.data());
        } catch (RuntimeException failure) { return false; }
    }
    public boolean set(BlockPos pos, BlockState next) {
        if (!capture(pos)) return false;
        BlockPos key = pos.immutable();
        if (level.getBlockState(key).equals(next)) return true;
        return level.setBlock(key, next, 3) && level.getBlockState(key).equals(next);
    }
    /** For blocks whose neighbor callbacks can legitimately change properties (e.g. fences). */
    public boolean setMatching(BlockPos pos, BlockState next, java.util.function.Predicate<BlockState> accepted) {
        if (!capture(pos)) return false;
        BlockPos key = pos.immutable();
        if (level.getBlockState(key).equals(next)) return accepted.test(level.getBlockState(key));
        return level.setBlock(key, next, 3) && accepted.test(level.getBlockState(key));
    }
    /** Restores every captured state in reverse order; then rechecks all snapshots after callbacks. */
    public boolean rollback() {
        boolean complete = true;
        var entries = new ArrayList<>(before.entrySet());
        for (int i = entries.size() - 1; i >= 0; i--) {
            var entry = entries.get(i); BlockPos pos = entry.getKey(); Before old = entry.getValue();
            try {
                if (!level.hasChunkAt(pos) || level.isOutsideBuildHeight(pos)) { complete = false; continue; }
                if (!level.getBlockState(pos).equals(old.state())) level.setBlock(pos, old.state(), 3);
                if (!level.getBlockState(pos).equals(old.state())) { complete = false; continue; }
                if (old.data() != null) {
                    BlockEntity restored = level.getBlockEntity(pos);
                    if (restored == null || restored.isRemoved()) { complete = false; continue; }
                    restored.load(old.data().copy()); restored.setChanged();
                    if (!restored.saveWithoutMetadata().equals(old.data())) complete = false;
                } else if (level.getBlockEntity(pos) != null) {
                    complete = false;
                }
            } catch (RuntimeException failure) { complete = false; }
        }
        // A later restoration can trigger multipart callbacks that change a cell already
        // checked above. Never report success until the whole footprint is rechecked.
        for (var entry : entries) {
            BlockPos pos = entry.getKey(); Before old = entry.getValue();
            try {
                if (!level.hasChunkAt(pos) || level.isOutsideBuildHeight(pos)
                        || !level.getBlockState(pos).equals(old.state())) { complete = false; continue; }
                BlockEntity be = level.getBlockEntity(pos);
                if (old.data() == null ? be != null : be == null || be.isRemoved()
                        || !be.saveWithoutMetadata().equals(old.data())) complete = false;
            } catch (RuntimeException failure) { complete = false; }
        }
        return complete;
    }
}
