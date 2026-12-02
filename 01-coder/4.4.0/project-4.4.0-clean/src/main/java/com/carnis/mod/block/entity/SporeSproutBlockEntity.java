package com.carnis.mod.block.entity;

import com.carnis.mod.block.SporeSproutBlock;
import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import software.bernie.geckolib.animatable.GeoBlockEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.util.GeckoLibUtil;

public final class SporeSproutBlockEntity extends BlockEntity implements GeoBlockEntity {
    private static final int MAX_COOLDOWN_TICKS = 350;
    private static final String COOLDOWN_TAG = "CooldownTicks";
    private static final String CANOPY_TAG = "Canopy";
    /** Дыхание Спорового Исполина: высота жерла над этим ростком (уровень чаши). */
    public static final int CANOPY_VENT_DY = 8;

    private int cooldownTicks;
    // 4.4.0: росток, в который личинка-отпрыск вырастила Исполина (см. BroodLarvaEntity):
    // жерло купола празднует дыхание спорами и миазмой прямо из этой позиции.
    private boolean canopy;

    public SporeSproutBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.SPORE_SPROUT.get(), pos, state);
    }

    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);

    @Override public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }

    @Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) { }

    public int getCooldownTicks() {
        return cooldownTicks;
    }

    public boolean isCanopy() {
        return canopy;
    }

    /** Личинка помечает росток основанием Исполина — клиент начинает дышать жерлом. */
    public void setCanopy(boolean canopy) {
        this.canopy = canopy;
        setChanged();
        Level level = getLevel();
        BlockState state = getBlockState();
        if (level != null && !level.isClientSide) {
            // Разослать клиентам обновлённый тег — иначе animateTick на клиенте
            // не узнает о флаге до перезагрузки чанка.
            level.sendBlockUpdated(worldPosition, state, state, 3);
        }
    }

    @Override
    public net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket getUpdatePacket() {
        return net.minecraft.network.protocol.game.ClientboundBlockEntityDataPacket.create(this);
    }

    @Override
    public CompoundTag getUpdateTag() {
        return saveWithFullMetadata();
    }

    @Override
    public void handleUpdateTag(CompoundTag tag) {
        load(tag);
    }

    public void startCooldown(int ticks) {
        cooldownTicks = Math.max(0, Math.min(MAX_COOLDOWN_TICKS, ticks));
        setChanged();
    }

    @Override
    protected void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag);
        tag.putInt(COOLDOWN_TAG, cooldownTicks);
        tag.putBoolean(CANOPY_TAG, canopy);
    }

    @Override
    public void load(CompoundTag tag) {
        super.load(tag);
        cooldownTicks = Math.max(0, Math.min(MAX_COOLDOWN_TICKS, tag.getInt(COOLDOWN_TAG)));
        canopy = tag.getBoolean(CANOPY_TAG);
    }

    public static void serverTick(Level level, BlockPos pos, BlockState state, SporeSproutBlockEntity sprout) {
        if (!(level instanceof ServerLevel)) return;

        if (sprout.cooldownTicks > 0) {
            sprout.cooldownTicks--;
            sprout.setChanged();
        }

        if (state.hasProperty(SporeSproutBlock.CLOSED)) {
            boolean shouldBeClosed = sprout.cooldownTicks > 0;
            if (state.getValue(SporeSproutBlock.CLOSED) != shouldBeClosed) {
                level.setBlock(pos, state.setValue(SporeSproutBlock.CLOSED, shouldBeClosed), 3);
            }
        }
    }
}
