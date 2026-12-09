package com.carnis.mod.block;

import com.carnis.mod.block.entity.PulsingHeartBlockEntity;
import com.carnis.mod.init.ModBlockEntities;
import com.carnis.mod.capability.biomass.PlayerBiomassCapability;
import com.carnis.mod.capability.biomass.PlayerBiomassEvents;
import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.event.ProgressionEvents;
import com.carnis.mod.init.ModParticles;
import com.carnis.mod.init.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.level.block.BaseEntityBlock;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

import javax.annotation.Nullable;

public final class PulsingHeartBlock extends BaseEntityBlock {
    private static final VoxelShape SHAPE = box(
            2.0D,
            0.0D,
            2.0D,
            14.0D,
            15.0D,
            14.0D
    );

    public PulsingHeartBlock(BlockBehaviour.Properties properties) {
        super(properties);
    }

    /**
     * 3.18.3: при появлении сердца оно встаёт на учёт сети улья и
     * пробуждает ближайшие очаги плоти — «сердце бьётся, плоть
     * распространяется». Учёт и толчок — оба зависят от живого сердца.
     */
    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moving) {
        super.onPlace(state, level, pos, old, moving);
        if (!old.is(state.getBlock()) && level instanceof net.minecraft.server.level.ServerLevel server) {
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, true);
            // A placed heart is not yet bound. The infected-member birth path applies
            // its initial star only after ownership and maturation are confirmed.
        }
    }

    /** Only an actual player item placement; worldgen and gestation never pass here. */
    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, @Nullable LivingEntity placer, ItemStack stack) {
        super.setPlacedBy(level, pos, state, placer, stack);
        if (level instanceof ServerLevel && placer instanceof Player
                && level.getBlockEntity(pos) instanceof PulsingHeartBlockEntity heart)
            heart.beginManualPlacement();
    }

    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState next, boolean moving) {
        if (!state.is(next.getBlock()) && level instanceof net.minecraft.server.level.ServerLevel server) {
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, false);
        }
        super.onRemove(state, level, pos, next, moving);
    }

    @Override
    public RenderShape getRenderShape(BlockState state) {
        return RenderShape.ENTITYBLOCK_ANIMATED;
    }

    @Nullable
    @Override
    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return ModBlockEntities.PULSING_HEART.get().create(pos, state);
    }

    @Nullable
    @Override
    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(
            Level level,
            BlockState state,
            BlockEntityType<T> blockEntityType
    ) {
        if (level.isClientSide()) {
            return createTickerHelper(blockEntityType, ModBlockEntities.PULSING_HEART.get(),
                    com.carnis.mod.client.HeartAmbientTicker::tick);
        }

        return createTickerHelper(
                blockEntityType,
                ModBlockEntities.PULSING_HEART.get(),
                PulsingHeartBlockEntity::serverTick
        );
    }

    /**
     * Ритуал Кровотока (2026-11-29): приседание + ПКМ пустой рукой по Сердцу
     * отдаёт личную биомассу ({@code bloodflow_cost} из конфига) сердцу;
     * взамен сосуд получает Регенерацию II и Силу I на 90 секунд. Удержание —
     * за собой, а не за сердце: Улей даёт силу тем, кто вкладывает в него плоть.
     *
     * <p>API 1.20.1: метода {@code useWithoutItem} в этой версии нет —
     * блок переопределяет {@link #use(BlockState, Level, BlockPos, Player,
     * net.minecraft.world.InteractionHand, BlockHitResult) use} с теми же
     * правилами: только основная рука и только пустая.
     */
    @Override
    public InteractionResult use(BlockState state, Level level, BlockPos pos,
            Player player, InteractionHand hand, BlockHitResult hitResult) {
        if (hand != InteractionHand.MAIN_HAND) {
            return InteractionResult.PASS;
        }
        if (!player.getItemInHand(hand).isEmpty()) {
            // Ритуал — только пустой рукой: с предметом в руке работает обычное использование.
            return InteractionResult.PASS;
        }
        if (level.isClientSide) {
            return player.isCrouching() ? InteractionResult.SUCCESS : InteractionResult.PASS;
        }
        if (!(player instanceof ServerPlayer serverPlayer)) {
            return InteractionResult.PASS;
        }
        if (!player.isCrouching()) {
            return InteractionResult.PASS;
        }
        long cost = CarnisConfig.SERVER.bloodflowCost.get().longValue();
        var optional = player.getCapability(PlayerBiomassCapability.PLAYER_BIOMASS);
        com.carnis.mod.world.BloodflowTransfer.Result transfer =
                level instanceof ServerLevel serverLevel
                ? optional.map(data -> com.carnis.mod.world.BloodflowTransfer.toLegacyHeart(serverLevel, pos, data, cost))
                    .orElse(com.carnis.mod.world.BloodflowTransfer.Result.HEART_UNAVAILABLE)
                : com.carnis.mod.world.BloodflowTransfer.Result.HEART_UNAVAILABLE;
        if (transfer != com.carnis.mod.world.BloodflowTransfer.Result.SUCCESS) {
            if (transfer == com.carnis.mod.world.BloodflowTransfer.Result.UNCERTAIN) {
                com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=bloodflow_player_uncertain player={} dimension={} pos={} amount={} world_save_atomic=false",
                        serverPlayer.getUUID(), level.dimension(), pos, cost);
                PlayerBiomassEvents.syncToPlayer(serverPlayer);
                serverPlayer.sendSystemMessage(Component.translatable("message.carnis.bloodflow_uncertain"));
            } else if (transfer == com.carnis.mod.world.BloodflowTransfer.Result.POOR) {
                long have = optional.map(data -> data.getBiomassPoints()).orElse(0L);
                serverPlayer.sendSystemMessage(Component.translatable(
                        "message.carnis.bloodflow_poor", String.valueOf(cost), String.valueOf(have)));
            } else {
                serverPlayer.sendSystemMessage(Component.translatable("message.carnis.bloodflow_unavailable"));
            }
            return InteractionResult.CONSUME;
        }
        // Give eligible organs first opportunity after the durable credit, before
        // accelerated random ticks can immediately consume the entire offering.
        if (level instanceof ServerLevel server && level.getBlockEntity(pos) instanceof PulsingHeartBlockEntity heart) {
            try { heart.prioritizeOrganDevelopment(server); }
            catch (RuntimeException failure) {
                // The offering is already committed; never repeat or refund it because an organ attempt failed.
                com.carnis.mod.CarnisMod.LOGGER.error("[CarnisEconomy] event=heart_organ_after_bloodflow_error pos={} reason={} world_save_atomic=false", pos, failure.toString());
            }
        }
        PlayerBiomassEvents.syncToPlayer(serverPlayer);
        serverPlayer.addEffect(new MobEffectInstance(MobEffects.REGENERATION, 1800, 1, false, true));
        serverPlayer.addEffect(new MobEffectInstance(MobEffects.DAMAGE_BOOST, 1800, 0, false, true));
        level.playSound(null, pos, ModSounds.PULSING_HEART_BEAT.get(), SoundSource.BLOCKS, 1.0F, 1.0F);
        if (level instanceof ServerLevel serverLevel) {
            serverLevel.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                    pos.getX() + 0.5D, pos.getY() + 0.8D, pos.getZ() + 0.5D,
                    36, 0.45D, 0.4D, 0.45D, 0.08D);
        }
        serverPlayer.sendSystemMessage(Component.translatable(
                "message.carnis.bloodflow_ok", String.valueOf(cost)));
        ProgressionEvents.awardBloodflowRitual(serverPlayer);
        return InteractionResult.CONSUME;
    }

    @Override
    public VoxelShape getShape(
            BlockState state,
            BlockGetter level,
            BlockPos pos,
            CollisionContext context
    ) {
        return SHAPE;
    }
}
