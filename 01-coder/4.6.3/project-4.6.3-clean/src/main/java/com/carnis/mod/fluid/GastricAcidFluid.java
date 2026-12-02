package com.carnis.mod.fluid;

import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.init.ModFluids;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.level.material.Fluids;
import net.minecraftforge.fluids.ForgeFlowingFluid;

public final class GastricAcidFluid {
    private GastricAcidFluid() { }

    private static boolean interact(Level level, BlockPos pos) {
        if (!(level instanceof ServerLevel server) || !level.getBlockState(pos).is(ModBlocks.GASTRIC_ACID.get())) return false;
        // Вода нейтрализует кислоту: обе клетки гаснут в пар.
        for (Direction dir : Direction.values()) {
            BlockPos other = pos.relative(dir);
            if (level.isOutsideBuildHeight(other) || !level.hasChunkAt(other)) continue;
            if (level.getBlockState(other).is(Blocks.WATER) && level.getFluidState(other).isSource()) {
                level.setBlockAndUpdate(pos, Blocks.AIR.defaultBlockState());
                level.setBlockAndUpdate(other, Blocks.WATER.defaultBlockState());
                server.sendParticles(ParticleTypes.CLOUD, pos.getX() + .5, pos.getY() + .5, pos.getZ() + .5,
                        14, .3, .3, .3, .02);
                server.playSound(null, pos, SoundEvents.FIRE_EXTINGUISH, SoundSource.BLOCKS, 0.7F, 1.1F);
                return true;
            }
        }
        return false;
    }

    private static void reschedule(Level level, BlockPos pos) {
        FluidState current = level.getFluidState(pos);
        if (current.getType().isSame(ModFluids.GASTRIC_ACID_SOURCE.get())) {
            level.scheduleTick(pos, current.getType(), 20);
        }
    }

    public static final class Source extends ForgeFlowingFluid.Source {
        public Source() { super(ModFluids.acidProperties()); }
        @Override public void tick(Level level, BlockPos pos, FluidState state) {
            if (interact(level, pos)) return;
            super.tick(level, pos, state);
            reschedule(level, pos);
        }
    }

    public static final class Flowing extends ForgeFlowingFluid.Flowing {
        public Flowing() { super(ModFluids.acidProperties()); }
        @Override public void tick(Level level, BlockPos pos, FluidState state) {
            if (interact(level, pos)) return;
            super.tick(level, pos, state);
            reschedule(level, pos);
        }
    }
}
