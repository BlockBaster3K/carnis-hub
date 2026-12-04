package net.minecraft.server.level;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.entity.BlockEntity;
import java.util.*;
public class ServerLevel {
    public final Map<BlockPos, BlockState> states = new HashMap<>();
    public final Map<BlockPos, BlockEntity> entities = new HashMap<>();
    public java.util.function.BiConsumer<BlockPos, BlockState> afterWrite;
    public final Set<BlockPos> unloaded = new HashSet<>();
    public final Set<BlockPos> failWrites = new HashSet<>();
    public boolean hasChunkAt(BlockPos pos) { return !unloaded.contains(pos); }
    public boolean isOutsideBuildHeight(BlockPos pos) { return false; }
    public BlockState getBlockState(BlockPos pos) { return states.get(pos); }
    public BlockEntity getBlockEntity(BlockPos pos) { return entities.get(pos); }
    public boolean setBlock(BlockPos pos, BlockState state, int flags) {
        if (failWrites.contains(pos)) return false;
        states.put(pos, state);
        if (state.hasBlockEntity()) entities.put(pos, new BlockEntity()); else entities.remove(pos);
        if (afterWrite != null) afterWrite.accept(pos, state);
        return true;
    }
}
