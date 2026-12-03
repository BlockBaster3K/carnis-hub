package com.carnis.mod.block;

import com.carnis.mod.block.entity.EyeRelayBlockEntity;
import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.AxeItem;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.BlockHitResult;
import javax.annotation.Nullable;

/** Two-block relay; the lower half owns and renders the BlockEntity. */
public final class EyeRelayBlock extends BaseEntityBlock {
    public static final BooleanProperty ACTIVE = BooleanProperty.create("active");
    public static final BooleanProperty UPPER = BooleanProperty.create("upper");
    public EyeRelayBlock(BlockBehaviour.Properties properties) {
        super(properties); registerDefaultState(stateDefinition.any().setValue(ACTIVE, true).setValue(UPPER, false));
    }
    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) { builder.add(ACTIVE, UPPER); }
    @Override public RenderShape getRenderShape(BlockState state) { return RenderShape.ENTITYBLOCK_ANIMATED; }
    @Nullable @Override public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return state.getValue(UPPER) ? null : new EyeRelayBlockEntity(pos, state);
    }
    @Nullable @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
        return state.getValue(UPPER) ? null : createTickerHelper(type, ModBlockEntities.EYE_RELAY.get(), EyeRelayBlockEntity::tick);
    }
    @Nullable @Override public BlockState getStateForPlacement(BlockPlaceContext context) {
        Level level = context.getLevel(); BlockPos top = context.getClickedPos().above();
        if (level.isOutsideBuildHeight(top) || !level.getWorldBorder().isWithinBounds(top)
                || !level.getBlockState(top).canBeReplaced(context)) return null;
        return defaultBlockState();
    }
    @Override public void setPlacedBy(Level level, BlockPos pos, BlockState state, @Nullable LivingEntity placer, ItemStack stack) {
        super.setPlacedBy(level, pos, state, placer, stack);
        if (!level.isClientSide) level.setBlockAndUpdate(pos.above(), state.setValue(UPPER, true));
    }
    @Override public float getDestroyProgress(BlockState state, Player player, BlockGetter level, BlockPos pos) {
        if (player.isCreative()) return super.getDestroyProgress(state, player, level, pos);
        if (!(player.getMainHandItem().getItem() instanceof AxeItem axe) || axe.getTier().getLevel() < 2) return 0.0F;
        return super.getDestroyProgress(state, player, level, pos);
    }
    public static boolean isComplete(Level level, BlockPos bottom) {
        BlockState a = level.getBlockState(bottom), b = level.getBlockState(bottom.above());
        return a.is(com.carnis.mod.init.ModBlocks.EYE_RELAY.get()) && !a.getValue(UPPER)
                && b.is(com.carnis.mod.init.ModBlocks.EYE_RELAY.get()) && b.getValue(UPPER);
    }
    public static void setActive(ServerLevel level, BlockPos bottom, boolean active) {
        for (BlockPos p : new BlockPos[]{bottom, bottom.above()}) {
            BlockState state = level.getBlockState(p);
            if (state.is(com.carnis.mod.init.ModBlocks.EYE_RELAY.get()) && state.getValue(ACTIVE) != active)
                level.setBlockAndUpdate(p, state.setValue(ACTIVE, active));
        }
    }
    @Override public InteractionResult use(BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
        BlockPos bottom = state.getValue(UPPER) ? pos.below() : pos;
        if (level instanceof ServerLevel server && isComplete(level, bottom)
                && level.getBlockEntity(bottom) instanceof EyeRelayBlockEntity relay && relay.disable(server)) setActive(server, bottom, false);
        return InteractionResult.sidedSuccess(level.isClientSide);
    }
    @Override public void onRemove(BlockState state, Level level, BlockPos pos, BlockState next, boolean moving) {
        if (!state.is(next.getBlock()) && level instanceof ServerLevel server) {
            boolean upper = state.getValue(UPPER);
            if (!upper && level.getBlockEntity(pos) instanceof EyeRelayBlockEntity relay) relay.removed(server);
            BlockPos other = upper ? pos.below() : pos.above(); BlockState otherState = level.getBlockState(other);
            if (otherState.is(this) && otherState.getValue(UPPER) != upper) level.removeBlock(other, false);
        }
        super.onRemove(state, level, pos, next, moving);
    }
}
