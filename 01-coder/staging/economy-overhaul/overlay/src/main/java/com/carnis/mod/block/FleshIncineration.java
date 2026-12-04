package com.carnis.mod.block;

import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.network.ModMessages;
import com.carnis.mod.world.CarnisWorldData;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.state.BlockState;

public final class FleshIncineration {
    private FleshIncineration() { }

    /**
     * Порог «очень высокой» адаптации к огню у Улья. Согласован с порогом
     * окремнения (300) — та же шкала «очень высокий» в параметрах адаптации.
     */
    public static final long VERY_HIGH_FIRE_ADAPTATION = 300L;

    /**
     * Шанс, что плоть загорится за один проход проверки.
     *
     * <p>Обычный Улей: 0.6 — плоть у лавы/огня загорается надёжно.
     * Очень высокая адаптация к огню: 0.02 — Улей почти не горит,
     * но шанс остаётся всегда (по решению заказчика). Единственная
     * полная защита от огня у плоти — огнеупорный, кислотный
     * (acid_flesh) и храмовый (spire_flesh) субстрат: они не горят вовсе.
     */
    public static float igniteChance(ServerLevel level) {
        return CarnisWorldData.get(level).getFireAdaptation() >= VERY_HIGH_FIRE_ADAPTATION ? 0.02F : 0.6F;
    }

    /** Подвержена ли клетка огню или лаве по соседству. */
    public static boolean exposedToFireOrLava(ServerLevel level, BlockPos pos) {
        for (Direction direction : Direction.values()) {
            BlockPos adjacent = pos.relative(direction);
            if (!level.isOutsideBuildHeight(adjacent) && level.hasChunkAt(adjacent)
                    && (level.getBlockState(adjacent).is(BlockTags.FIRE)
                    || level.getFluidState(adjacent).is(FluidTags.LAVA))) return true;
        }
        return false;
    }

    public static void burn(ServerLevel level, BlockPos pos, BlockState state) {
        tryBurn(level, pos, state);
    }

    /** Returns false if the supplied state is not burnable or replacement fails. */
    public static boolean tryBurn(ServerLevel level, BlockPos pos, BlockState state) {
        // Кислотная и храмовая плоть не горят никогда (решение заказчика 2026-11-29).
        if (state.is(ModBlocks.ACID_FLESH.get()) || state.is(ModBlocks.SPIRE_FLESH.get())) return false;
        if (!state.is(ModBlocks.LIVING_FLESH.get()) && !state.is(ModBlocks.OSSIFIED_FLESH.get())) return false;
        if (!level.getBlockState(pos).equals(state)) return false;
        // Preserve unresolved economic operations; ordinary committed tissue still burns.
        if (!com.carnis.mod.economy.DestructionFence.allowed(level, pos)) return false;
        if (!level.setBlockAndUpdate(pos, ModBlocks.CHARRED_FLESH.get().defaultBlockState())) return false;
        CarnisWorldData data = CarnisWorldData.get(level);
        data.addAdaptation(CarnisWorldData.AdaptationType.FIRE, 5L);
        if (!com.carnis.mod.world.HiveNetwork.shielded(level, pos))
            data.extendChunkShock(new ChunkPos(pos), level.getGameTime(), 20L);
        ModMessages.sendToPlayersInLevel(level);
        level.sendParticles(ParticleTypes.SMOKE, pos.getX() + 0.5D, pos.getY() + 0.5D,
                pos.getZ() + 0.5D, 16, 0.35D, 0.35D, 0.35D, 0.02D);
        level.sendParticles(ParticleTypes.FLAME, pos.getX() + 0.5D, pos.getY() + 0.5D,
                pos.getZ() + 0.5D, 8, 0.3D, 0.3D, 0.3D, 0.02D);
        return true;
    }
}
