package com.carnis.mod.world;

import com.carnis.mod.block.EyeRelayBlock;
import com.carnis.mod.block.entity.EyeRelayBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.saveddata.SavedData;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** Persistent slots, kept in world data so destroying a relay cannot bypass cooldown via chunk unloading. */
public final class EyeRelayNetwork extends SavedData {
    private final Map<Long, Eye> eyes = new HashMap<>();
    private static final class Slot { BlockPos pos; UUID token; long destroyedUntil, disabledUntil, nextAttempt; }
    private static final class Eye {
        boolean great; final Slot[] slots = {new Slot(), new Slot()};
        BlockPos heart; UUID nexus; long nextCenterSearch;
    }
    public static EyeRelayNetwork get(ServerLevel level) {
        return level.getDataStorage().computeIfAbsent(EyeRelayNetwork::load, EyeRelayNetwork::new, "carnis_eye_relays");
    }
    public static EyeRelayNetwork load(CompoundTag tag) {
        EyeRelayNetwork data = new EyeRelayNetwork();
        ListTag list = tag.getList("Eyes", Tag.TAG_COMPOUND);
        for (int i = 0; i < list.size(); i++) {
            CompoundTag entry = list.getCompound(i); Eye eye = new Eye(); eye.great = entry.getBoolean("Great");
            for (int n = 0; n < 2; n++) {
                CompoundTag s = entry.getCompound("Slot" + n); Slot slot = eye.slots[n];
                if (s.contains("Pos") && s.hasUUID("Token")) { slot.pos = BlockPos.of(s.getLong("Pos")); slot.token = s.getUUID("Token"); }
                slot.destroyedUntil = s.getLong("DestroyedUntil"); slot.disabledUntil = s.getLong("DisabledUntil");
            }
            data.eyes.put(entry.getLong("Eye"), eye);
        }
        return data;
    }
    @Override public CompoundTag save(CompoundTag tag) {
        ListTag list = new ListTag();
        eyes.forEach((pos, eye) -> {
            CompoundTag entry = new CompoundTag(); entry.putLong("Eye", pos); entry.putBoolean("Great", eye.great);
            for (int i = 0; i < 2; i++) {
                Slot slot = eye.slots[i]; CompoundTag s = new CompoundTag();
                if (slot.pos != null && slot.token != null) { s.putLong("Pos", slot.pos.asLong()); s.putUUID("Token", slot.token); }
                s.putLong("DestroyedUntil", slot.destroyedUntil); s.putLong("DisabledUntil", slot.disabledUntil); entry.put("Slot" + i, s);
            }
            list.add(entry);
        });
        tag.put("Eyes", list); return tag;
    }
    private Eye ensure(BlockPos pos, boolean great) {
        Eye eye = eyes.get(pos.asLong());
        if (eye == null) { eye = new Eye(); eye.great = great; eyes.put(pos.asLong(), eye); setDirty(); }
        return eye;
    }
    public boolean owns(BlockPos eyePos, int index, BlockPos relay, UUID token) {
        Eye eye = eyes.get(eyePos.asLong());
        if (eye == null || index < 0 || index >= (eye.great ? 2 : 1) || token == null) return false;
        Slot s = eye.slots[index]; return relay.equals(s.pos) && token.equals(s.token);
    }
    public boolean enabled(ServerLevel level, BlockPos eye, int slot, BlockPos relay, UUID token) {
        return owns(eye, slot, relay, token) && eyes.get(eye.asLong()).slots[slot].disabledUntil <= level.getGameTime();
    }
    public boolean disable(ServerLevel level, BlockPos pos, int index, BlockPos relay, UUID token) {
        if (!owns(pos, index, relay, token)) return false;
        Eye eye = eyes.get(pos.asLong()); Slot s = eye.slots[index];
        if (s.disabledUntil > level.getGameTime()) return false;
        s.disabledUntil = level.getGameTime() + (eye.great ? 3600L : 1800L); setDirty(); return true;
    }
    public void destroyed(ServerLevel level, BlockPos pos, int index, BlockPos relay, UUID token) {
        if (!owns(pos, index, relay, token)) return;
        Eye eye = eyes.get(pos.asLong()); Slot s = eye.slots[index];
        s.pos = null; s.token = null; s.disabledUntil = 0L;
        s.destroyedUntil = level.getGameTime() + (eye.great ? 6000L : 3600L); setDirty();
    }
    /** Called before replacing the eye; unloaded orphan relays clean themselves up when loaded. */
    public void removeEye(ServerLevel level, BlockPos pos, boolean upgrade) {
        Eye old = eyes.remove(pos.asLong()); if (old == null) return;
        if (upgrade) {
            Eye next = new Eye(); next.great = true;
            next.slots[0].destroyedUntil = old.slots[0].destroyedUntil;
            next.slots[1].destroyedUntil = old.slots[0].destroyedUntil; eyes.put(pos.asLong(), next);
        }
        setDirty();
        for (Slot slot : old.slots) if (slot.pos != null && level.hasChunkAt(slot.pos)
                && level.getBlockEntity(slot.pos) instanceof EyeRelayBlockEntity relay && slot.token.equals(relay.token()))
            level.removeBlock(slot.pos, false);
    }
    private boolean centerAvailable(ServerLevel level, BlockPos pos, Eye eye) {
        if (eye.heart != null && level.hasChunkAt(eye.heart)
                && level.getBlockEntity(eye.heart) instanceof com.carnis.mod.block.entity.PulsingHeartBlockEntity) return true;
        if (eye.nexus != null && level.getEntity(eye.nexus) instanceof com.carnis.mod.entity.CerebralNexusEntity n
                && n.isAlive() && n.blockPosition().distSqr(pos) <= 96D * 96D) return true;
        eye.heart = null; eye.nexus = null;
        if (level.getGameTime() < eye.nextCenterSearch) return false;
        eye.nextCenterSearch = level.getGameTime() + 20;
        var h = HiveNetwork.nearestHeart(level, pos, 32);
        if (h != null) { eye.heart = h.getBlockPos().immutable(); return true; }
        var n = HiveCommand.resolveNexus(level, pos, null);
        if (n != null) { eye.nexus = n.getUUID(); return true; }
        return false;
    }
    private boolean valid(ServerLevel level, BlockPos pos, int index, Slot s) {
        return s.pos != null && s.token != null && level.hasChunkAt(s.pos)
                && level.getBlockEntity(s.pos) instanceof EyeRelayBlockEntity relay
                && s.token.equals(relay.token()) && pos.equals(relay.eyePos()) && relay.slot() == index
                && EyeRelayBlock.isComplete(level, s.pos);
    }
    /** Read-only except cached center; safe while iterating block entities. */
    public int activeEye(ServerLevel level, BlockPos pos, boolean great) {
        Eye eye = eyes.get(pos.asLong()); if (eye == null || eye.great != great || !centerAvailable(level, pos, eye)) return 0;
        int count = 0;
        for (int i = 0; i < (great ? 2 : 1); i++) if (valid(level, pos, i, eye.slots[i])
                && eye.slots[i].disabledUntil <= level.getGameTime()) count++;
        return count;
    }
    /** The actual cached center used by activeEye, not merely another nearby hive. */
    public boolean linkedTo(ServerLevel level, BlockPos pos, boolean great, BlockPos heart, UUID nexus) {
        if (activeEye(level, pos, great) == 0) return false;
        Eye eye = eyes.get(pos.asLong());
        if (heart != null && heart.equals(eye.heart)) return true;
        if (nexus != null && nexus.equals(eye.nexus)) return true;
        if (nexus != null && eye.heart != null && level.hasChunkAt(eye.heart)
                && level.getBlockEntity(eye.heart) instanceof com.carnis.mod.block.entity.PulsingHeartBlockEntity h) {
            var controller = h.controllingNexus(level);
            return controller != null && nexus.equals(controller.getUUID());
        }
        return false;
    }
    public BlockPos linkedHeart(ServerLevel level, BlockPos pos, boolean great) {
        if (activeEye(level, pos, great) == 0) return null;
        return eyes.get(pos.asLong()).heart;
    }
    public UUID linkedNexus(ServerLevel level, BlockPos pos, boolean great) {
        if (activeEye(level, pos, great) == 0) return null;
        return eyes.get(pos.asLong()).nexus;
    }
    public int tickEye(ServerLevel level, BlockPos pos, boolean great) {
        Eye eye = ensure(pos, great);
        if (eye.great != great) { removeEye(level, pos, great); eye = ensure(pos, great); }
        for (int i = 0; i < (great ? 2 : 1); i++) {
            Slot s = eye.slots[i];
            if (s.pos != null && level.hasChunkAt(s.pos) && !valid(level, pos, i, s)) {
                BlockPos old = s.pos;
                boolean owned = level.getBlockEntity(old) instanceof EyeRelayBlockEntity relay && s.token.equals(relay.token());
                s.pos = null; s.token = null; s.disabledUntil = 0;
                s.destroyedUntil = Math.max(s.destroyedUntil, level.getGameTime() + (great ? 6000L : 3600L)); setDirty();
                if (owned) level.removeBlock(old, false);
            }
            if (s.pos == null && level.getGameTime() >= s.destroyedUntil && level.getGameTime() >= s.nextAttempt) {
                s.nextAttempt = level.getGameTime() + 100;
                BlockPos site = findSite(level, pos, great);
                if (site == null) continue;
                var originalEye = com.carnis.mod.economy.EyeEconomy.binding(level, pos);
                UUID token = UUID.randomUUID(); s.pos = site; s.token = token; s.disabledUntil = 0; setDirty();
                boolean placed = level.setBlockAndUpdate(site, ModBlocks.EYE_RELAY.get().defaultBlockState())
                        && level.setBlockAndUpdate(site.above(), ModBlocks.EYE_RELAY.get().defaultBlockState().setValue(EyeRelayBlock.UPPER, true));
                if (placed && EyeRelayBlock.isComplete(level, site) && level.getBlockEntity(site) instanceof EyeRelayBlockEntity relay) {
                    var economicEye = com.carnis.mod.economy.EyeEconomy.binding(level, pos);
                    relay.bind(pos, i, token, originalEye != null && originalEye.equals(economicEye) ? originalEye.instance() : null);
                } else { if (level.getBlockState(site).is(ModBlocks.EYE_RELAY.get())) level.removeBlock(site, false); s.pos = null; s.token = null; setDirty(); }
            }
        }
        return activeEye(level, pos, great);
    }
    private BlockPos findSite(ServerLevel level, BlockPos eye, boolean great) {
        int min = great ? 49 : 19, max = great ? 68 : 28;
        for (int attempt = 0; attempt < 48; attempt++) {
            int dx = level.random.nextInt(max * 2 + 1) - max, dz = level.random.nextInt(max * 2 + 1) - max;
            for (int dy = -16; dy <= 16; dy++) {
                BlockPos p = eye.offset(dx, dy, dz); double dist = p.distSqr(eye);
                if (dist < min * min || dist > max * max || level.isOutsideBuildHeight(p.below())
                        || level.isOutsideBuildHeight(p.above()) || !level.hasChunkAt(p)
                        || !level.getWorldBorder().isWithinBounds(p)) continue;
                if (level.getBlockState(p).isAir() && level.getFluidState(p).isEmpty()
                        && level.getBlockState(p.above()).isAir() && level.getFluidState(p.above()).isEmpty()
                        && level.getBlockState(p.below()).isFaceSturdy(level, p.below(), net.minecraft.core.Direction.UP)) return p;
            }
        }
        return null;
    }
}
