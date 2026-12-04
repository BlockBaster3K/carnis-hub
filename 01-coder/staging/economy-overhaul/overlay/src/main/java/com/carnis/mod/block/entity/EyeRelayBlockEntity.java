package com.carnis.mod.block.entity;

import com.carnis.mod.block.EyeRelayBlock;
import com.carnis.mod.init.ModBlockEntities;
import com.carnis.mod.world.EyeRelayNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import software.bernie.geckolib.animatable.GeoBlockEntity;
import software.bernie.geckolib.core.animatable.instance.AnimatableInstanceCache;
import software.bernie.geckolib.core.animation.AnimatableManager;
import software.bernie.geckolib.core.animation.AnimationController;
import software.bernie.geckolib.core.animation.RawAnimation;
import software.bernie.geckolib.util.GeckoLibUtil;
import java.util.UUID;

public final class EyeRelayBlockEntity extends BlockEntity implements GeoBlockEntity {
    private static final RawAnimation ACTIVE = RawAnimation.begin().thenLoop("animation.synaptic_relay_pylon.idle_active");
    private static final RawAnimation SEVER = RawAnimation.begin().thenPlay("animation.synaptic_relay_pylon.deactivate");
    private static final RawAnimation SEVERED = RawAnimation.begin().thenLoop("animation.synaptic_relay_pylon.idle_severed");
    private static final RawAnimation RESTORE = RawAnimation.begin().thenPlay("animation.synaptic_relay_pylon.activate");
    private final AnimatableInstanceCache cache = GeckoLibUtil.createInstanceCache(this);
    private BlockPos eye; private int slot; private UUID token;
    private UUID economicEyeInstance;
    private boolean clientInitialized, previousActive;
    private int transitionTicks;
    public EyeRelayBlockEntity(BlockPos pos, BlockState state) { super(ModBlockEntities.EYE_RELAY.get(), pos, state); }
    public BlockPos eyePos() { return eye; }
    public int slot() { return slot; }
    public UUID token() { return token; }
    public UUID economicEyeInstance() { return economicEyeInstance; }
    /** Captured only at placement from the verified physical eye, not inferred later. */
    public void bind(BlockPos eye, int slot, UUID token, UUID economicEyeInstance) {
        this.eye = eye.immutable(); this.slot = slot; this.token = token; this.economicEyeInstance = economicEyeInstance; setChanged();
    }
    @Override protected void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag);
        if (eye != null && token != null) { tag.putLong("Eye", eye.asLong()); tag.putInt("Slot", slot); tag.putUUID("Token", token); }
        if (economicEyeInstance != null) tag.putUUID("EconomyEyeInstance", economicEyeInstance);
    }
    @Override public void load(CompoundTag tag) {
        super.load(tag);
        eye = null; token = null; economicEyeInstance = null;
        if (tag.contains("Eye", net.minecraft.nbt.Tag.TAG_LONG) && tag.contains("Slot", net.minecraft.nbt.Tag.TAG_INT)
                && tag.hasUUID("Token") && tag.getInt("Slot") >= 0 && tag.getInt("Slot") < 2) {
            eye = BlockPos.of(tag.getLong("Eye")); slot = tag.getInt("Slot"); token = tag.getUUID("Token");
            if (tag.hasUUID("EconomyEyeInstance")) economicEyeInstance = tag.getUUID("EconomyEyeInstance");
        }
    }
    public boolean disable(ServerLevel level) { return eye != null && EyeRelayNetwork.get(level).disable(level, eye, slot, worldPosition, token); }
    public void removed(ServerLevel level) { if (eye != null) EyeRelayNetwork.get(level).destroyed(level, eye, slot, worldPosition, token); }
    public static void tick(Level level, BlockPos pos, BlockState state, EyeRelayBlockEntity relay) {
        if (level.isClientSide) {
            boolean active = state.getValue(EyeRelayBlock.ACTIVE);
            if (!relay.clientInitialized) { relay.clientInitialized = true; relay.previousActive = active; }
            else if (relay.previousActive != active) { relay.previousActive = active; relay.transitionTicks = active ? 24 : 12; }
            else if (relay.transitionTicks > 0) relay.transitionTicks--;
            return;
        }
        if (!(level instanceof ServerLevel server) || Math.floorMod(server.getGameTime() + pos.asLong(), 10) != 0) return;
        EyeRelayNetwork net = EyeRelayNetwork.get(server);
        if (relay.eye != null && !net.owns(relay.eye, relay.slot, pos, relay.token)) { server.removeBlock(pos, false); return; }
        if (!EyeRelayBlock.isComplete(server, pos)) { server.removeBlock(pos, false); return; }
        EyeRelayBlock.setActive(server, pos, relay.eye != null && net.enabled(server, relay.eye, relay.slot, pos, relay.token));
    }
    @Override public net.minecraft.world.phys.AABB getRenderBoundingBox() {
        return new net.minecraft.world.phys.AABB(worldPosition).expandTowards(0.0D, 1.1D, 0.0D);
    }
    public boolean glowEnabled() { return previousActive || transitionTicks > 0; }
    @Override public void registerControllers(AnimatableManager.ControllerRegistrar controllers) {
        controllers.add(new AnimationController<>(this, "relay", 0, state -> state.setAndContinue(
                transitionTicks > 0 ? (previousActive ? RESTORE : SEVER) : previousActive ? ACTIVE : SEVERED)));
    }
    @Override public AnimatableInstanceCache getAnimatableInstanceCache() { return cache; }
}
