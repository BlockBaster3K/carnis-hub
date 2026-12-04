package com.carnis.mod.block.entity;

import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.entity.BroodLarvaEntity;
import com.carnis.mod.init.ModBlockEntities;
import com.carnis.mod.init.ModEntities;
import com.carnis.mod.init.ModParticles;
import com.carnis.mod.init.ModSounds;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.GameRules;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

/**
 * Бездная Пасть: улучшенный Желудочный Бассейн.
 * Привлекает сильнее (макс. дистанция 24 блока), держит больше добычи
 * (12), переваривает быстрее (150 тиков) и рождает отпрысков — личинки
 * улья. Мобы в пасть сваливаются те же, механика унаследована от
 * StomachPoolBlockEntity.
 */
public final class AbyssalMawBlockEntity extends StomachPoolBlockEntity {
    private static final int MAX_ATTRACTED = 12;
    private static final double MAX_RESERVATION_DISTANCE_SQUARED = 24.0D * 24.0D;
    private static final int DIGEST_TICKS = 150;

    public AbyssalMawBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.ABYSSAL_MAW.get(), pos, state);
    }

    protected AbyssalMawBlockEntity(BlockEntityType<? extends StomachPoolBlockEntity> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }

    @Override protected int maxAttracted() { return MAX_ATTRACTED; }

    @Override protected int digestTicks() { return DIGEST_TICKS; }

    @Override protected double maxReservationDistanceSquared() { return MAX_RESERVATION_DISTANCE_SQUARED; }

    public static void serverTick(Level level, BlockPos pos, BlockState state, AbyssalMawBlockEntity maw) {
        if (!(level instanceof ServerLevel server)) return;
        int interval = CarnisConfig.SERVER.abyssalMawLarvaInterval.get();
        if (interval <= 0) return;
        // Равномерная фаза спавна по позиции — пасти не синхронятся между собой.
        if (Math.floorMod(server.getGameTime(), interval) != Math.floorMod(pos.asLong(), interval)) return;
        if (!server.getGameRules().getBoolean(GameRules.RULE_MOBGRIEFING)) return;
        int cap = CarnisConfig.SERVER.abyssalMawLarvaCap.get();
        if (cap <= 0) return;
        int nearby = server.getEntitiesOfClass(BroodLarvaEntity.class,
                new AABB(pos).inflate(16.0D), BroodLarvaEntity::isAlive).size();
        if (nearby >= cap) return;
        BlockPos above = pos.above();
        if (!server.isEmptyBlock(above)) return;
        BroodLarvaEntity larva = ModEntities.BROOD_LARVA.get().create(server);
        if (larva == null) return;
        larva.moveTo(above.getX() + 0.5D, above.getY(), above.getZ() + 0.5D,
                server.random.nextFloat() * 360.0F, 0.0F);
        larva.setPersistenceRequired(); // детёныши пасти не деспавнятся
        var ticket = com.carnis.mod.economy.BasinEconomy.begin(server, pos,
                com.carnis.mod.economy.HiveSpendJournal.Action.MAW_LARVA, larva);
        if (ticket == null || !com.carnis.mod.economy.BasinEconomy.spawn(server, ticket, larva)) return;
        server.playSound(null, pos, ModSounds.HIVE_PULSE.get(), SoundSource.BLOCKS, 0.7F, 1.3F);
        server.sendParticles(ModParticles.BIOMASS_SPARK.get(), above.getX() + 0.5D, above.getY() + 0.3D,
                above.getZ() + 0.5D, 14, 0.2D, 0.15D, 0.2D, 0.02D);
    }

    public static void clientTick(Level level, BlockPos pos, BlockState state, AbyssalMawBlockEntity maw) {
        boolean active = maw.isDigesting();
        if (level.random.nextInt(active ? 2 : 12) != 0) return;
        double x = pos.getX() + .18 + level.random.nextDouble() * .64;
        double z = pos.getZ() + .18 + level.random.nextDouble() * .64;
        level.addParticle(active && level.random.nextBoolean()
                        ? ModParticles.BIOMASS_SPARK.get() : ParticleTypes.BUBBLE_POP,
                x, pos.getY() + .66, z, 0, .03, 0);
    }
}
