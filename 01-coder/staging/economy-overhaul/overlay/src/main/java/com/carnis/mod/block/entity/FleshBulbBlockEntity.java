package com.carnis.mod.block.entity;

import com.carnis.mod.block.FleshBulbBlock;
import com.carnis.mod.entity.ParasiticTendrilEntity;
import com.carnis.mod.init.ModBlockEntities;
import com.carnis.mod.init.ModEntities;
import com.carnis.mod.init.ModParticles;
import com.carnis.mod.init.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

public final class FleshBulbBlockEntity extends BlockEntity {
    private com.carnis.mod.economy.HiveNodeIdentity economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.unboundBlock();
    private int age;
    private int duration;
    private int nextHeartbeatAge;
    private int pulseTicksRemaining;
    private static final int MIN_HEARTBEAT_INTERVAL_TICKS = 13;
    public FleshBulbBlockEntity(BlockPos pos, BlockState state) { super(ModBlockEntities.FLESH_BULB.get(), pos, state); }
    @Override protected void saveAdditional(CompoundTag tag) {
        super.saveAdditional(tag);
        economicIdentity.write(tag);
        tag.putInt("Age", age);
        tag.putInt("Duration", duration);
        tag.putInt("NextHeartbeatAge", nextHeartbeatAge);
        tag.putInt("PulseTicksRemaining", pulseTicksRemaining);
    }
    @Override public void load(CompoundTag tag) {
        super.load(tag);
        economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.readBlock(tag);
        age = Math.max(0, tag.getInt("Age"));
        duration = tag.getInt("Duration");
        nextHeartbeatAge = Math.max(0, tag.getInt("NextHeartbeatAge"));
        pulseTicksRemaining = Math.max(0, Math.min(3, tag.getInt("PulseTicksRemaining")));
    }
    public boolean economicIdentityValid() { return economicIdentity.isValid(); }
    public java.util.UUID economicHiveId() { return economicIdentity.hive(); }
    public java.util.UUID economicInstanceId() { return economicIdentity.instance(); }
    public boolean bindEconomicIdentity(java.util.UUID hive, java.util.UUID instance) {
        if (!economicIdentity.bind(hive, instance)) return false;
        setChanged(); return true;
    }
    private java.util.UUID checkedHive(ServerLevel level) {
        if (!economicIdentity.isValid() || !economicIdentity.isBound() || isRemoved()
                || !level.hasChunkAt(worldPosition) || level.getBlockEntity(worldPosition) != this) return null;
        try {
            var data = com.carnis.mod.economy.HiveEconomyStore.attachExisting(level);
            var entry = data.block(worldPosition.asLong());
            return entry != null && entry.kind() == com.carnis.mod.economy.HiveOwnership.BlockKind.ORGAN
                    && entry.hive().equals(economicIdentity.hive()) && entry.instance().equals(economicIdentity.instance())
                    ? entry.hive() : null;
        } catch (java.io.IOException | IllegalStateException failure) {
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_lookup_error pos={} reason={}", worldPosition, failure.toString());
            return null;
        }
    }
    public void forgetOnRemoval(ServerLevel level) {
        java.util.UUID hive = checkedHive(level);
        if (hive == null) return;
        try {
            boolean removed = com.carnis.mod.economy.HiveEconomyStore.attachExisting(level)
                    .removeBlock(worldPosition.asLong(), economicIdentity.instance());
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_remove hive={} pos={} success={}", hive, worldPosition, removed);
        } catch (java.io.IOException | IllegalStateException failure) {
            com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_remove_error pos={} reason={}", worldPosition, failure.toString());
        }
    }

    private static ParasiticTendrilEntity newTendril(ServerLevel level, BlockPos pos, int index) {
        ParasiticTendrilEntity tendril = ModEntities.PARASITIC_TENDRIL.get().create(level);
        if (tendril == null) return null;
        // Legacy and paid bulb births are not manual free starter hives.
        tendril.excludeManualBootstrap();
        tendril.moveTo(pos.getX() + .5D + (index == 0 ? -0.18D : 0.18D), pos.getY(), pos.getZ() + .5D,
                level.random.nextFloat() * 360.0F, 0.0F);
        tendril.setPersistenceRequired();
        return tendril;
    }

    private static void hatchEffects(ServerLevel level, BlockPos pos) {
        level.playSound(null, pos, ModSounds.ACID_SPLASH.get(), SoundSource.BLOCKS, 1.0F, 1.0F);
        level.sendParticles(ModParticles.BIOMASS_SPARK.get(), pos.getX() + .5D, pos.getY() + .5D, pos.getZ() + .5D,
                48, .35D, .35D, .35D, .16D);
    }

    public static void serverTick(Level world, BlockPos pos, BlockState state, FleshBulbBlockEntity bulb) {
        if (!(world instanceof ServerLevel level)) return;
        if (bulb.duration < 1200 || bulb.duration > 1800) bulb.duration = 1200 + level.random.nextInt(601);
        bulb.age++;
        bulb.setChanged();
        if (bulb.age >= bulb.duration) {
            int count = 1 + level.random.nextInt(2);
            boolean bound = bulb.economicIdentity.isBound();
            java.util.UUID hive = bulb.checkedHive(level);
            if (!bulb.economicIdentity.isValid() || bound && hive == null) {
                if (level.getGameTime() % 200 == 0)
                    com.carnis.mod.CarnisMod.LOGGER.info("[CarnisEconomy] event=bulb_birth_blocked pos={} reason=identity", pos);
                return;
            }
            if (bound) {
                // A mature bulb can wait for funds or recovery without creating entities every tick.
                if (level.getGameTime() % 20 != 0) return;
                java.util.List<ParasiticTendrilEntity> children = new java.util.ArrayList<>();
                for (int i = 0; i < count; i++) {
                    ParasiticTendrilEntity tendril = newTendril(level, pos, i);
                    if (tendril != null) children.add(tendril);
                }
                var outcome = com.carnis.mod.economy.BulbBirthEconomy.hatch(level, pos, bulb, children);
                if (outcome == com.carnis.mod.economy.BulbBirthEconomy.Outcome.HATCHED) hatchEffects(level, pos);
                return;
            }
            // An unbound output of an unresolved spend must never become a free legacy birth.
            if (!com.carnis.mod.economy.BulbConstructionEconomy.legacyHatchAllowed(level, pos, bulb)) return;
            if (!level.removeBlock(pos, false)) return;
            hatchEffects(level, pos);
            for (int i = 0; i < count; i++) {
                ParasiticTendrilEntity tendril = newTendril(level, pos, i);
                if (tendril != null) level.addFreshEntity(tendril);
            }
            return;
        }
        // Accumulate the next onset; a changing modulo would collapse real intervals.
        if (bulb.age >= bulb.nextHeartbeatAge) {
            level.playSound(null, pos, ModSounds.PULSING_HEART_BEAT.get(), SoundSource.BLOCKS,
                    1.0F, 1.0F);
            int nominalInterval = 40 - (int)(30L * bulb.age / bulb.duration);
            int interval = Math.max(MIN_HEARTBEAT_INTERVAL_TICKS, nominalInterval);
            bulb.nextHeartbeatAge = bulb.age + interval;
            bulb.pulseTicksRemaining = 3;
        } else if (bulb.pulseTicksRemaining > 0) {
            bulb.pulseTicksRemaining--;
        }
        boolean pulse = bulb.pulseTicksRemaining > 0;
        if (state.getValue(FleshBulbBlock.PULSING) != pulse)
            level.setBlock(pos, state.setValue(FleshBulbBlock.PULSING, pulse), 3);
    }
}
