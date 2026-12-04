package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.economy.WaterInfectionFence;
import com.carnis.mod.init.ModBlocks;
import com.carnis.mod.init.ModParticles;
import com.carnis.mod.init.ModSounds;
import com.carnis.mod.world.HiveNetwork;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.util.List;

/**
 * Заражение воды плотью (2026-11-29). Ближайшая к плоти вода «зацветает» —
 * в ней прорастает водоросль (ванильная {@code seagrass}); на следующей
 * волне водоросль разлагается и замещает воду заражённой слизью. Дальше
 * слизь сама заражает смежные жидкие блоки — раз в 30 секунд (см.
 * {@code TaintedSludgeFluid}). Без живого якоря Улья плоть не цветёт.
 */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class WaterInfectionEvents {
    private static final int WAVE_PERIOD_TICKS = 600; // 30 секунд
    private static final int SEARCH_RADIUS = 24;
    private static final int WAVE_CHANGE_CAP = 64;

    private WaterInfectionEvents() {
    }

    @SubscribeEvent
    public static void onServerTick(TickEvent.ServerTickEvent event) {
        if (event.phase != TickEvent.Phase.END) {
            return;
        }
        long gameTime = event.getServer().getTickCount();
        if (Math.floorMod(gameTime, (long) WAVE_PERIOD_TICKS) != 0L) {
            return;
        }
        for (ServerLevel level : event.getServer().getAllLevels()) {
            if (!HiveNetwork.heartAlive(level)) {
                continue; // плоть спит без сердца
            }
            int changes = 0;
            for (ServerPlayer player : level.players()) {
                BlockPos center = player.blockPosition();
                List<BlockPos> flesh = HiveNetwork.get(level)
                        .positions(HiveNetwork.Kind.INFECTION, center, SEARCH_RADIUS);
                for (BlockPos fleshPos : flesh) {
                    if (changes >= WAVE_CHANGE_CAP) {
                        break;
                    }
                    var waterSource = WaterInfectionFence.capture(level, fleshPos);
                    if (waterSource == null) continue;
                    for (Direction direction : Direction.values()) {
                        if (!WaterInfectionFence.valid(level, waterSource)) break;
                        BlockPos waterPos = fleshPos.relative(direction);
                        if (level.isOutsideBuildHeight(waterPos) || !level.hasChunkAt(waterPos)) {
                            continue;
                        }
                        if (changes >= WAVE_CHANGE_CAP) {
                            break;
                        }
                        BlockState state = level.getBlockState(waterPos);
                        if (state.is(Blocks.SEAGRASS) || state.is(Blocks.TALL_SEAGRASS)) {
                            changes += rotAndInfect(level, waterSource, waterPos, state) ? 1 : 0;
                        } else if (isWater(state)) {
                            changes += bloom(level, waterSource, waterPos, state) ? 1 : 0;
                        }
                    }
                }
                if (changes >= WAVE_CHANGE_CAP) {
                    break;
                }
            }
        }
    }

    private static boolean isWater(BlockState state) {
        return state.is(Blocks.WATER); // есть и исчезающий источник, и течение — один блок
    }

    /** Этап А: в воде прорастает водоросль (если есть опора) — иначе сразу слизь. */
    private static boolean bloom(ServerLevel level, WaterInfectionFence.Source source, BlockPos pos, BlockState water) {
        if (!WaterInfectionFence.target(level, source, pos) || !level.getBlockState(pos).equals(water)) return false;
        BlockState below = level.getBlockState(pos.below());
        boolean hasSupport = below.isFaceSturdy(level, pos.below(), Direction.UP);
        if (hasSupport) {
            BlockState seagrass = Blocks.SEAGRASS.defaultBlockState();
            if (seagrass.canSurvive(level, pos) && WaterInfectionFence.target(level, source, pos)
                    && level.getBlockState(pos).equals(water) && level.setBlockAndUpdate(pos, seagrass)) {
                level.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                        pos.getX() + 0.5D, pos.getY() + 0.4D, pos.getZ() + 0.5D,
                        6, 0.2D, 0.25D, 0.2D, 0.02D);
                return true;
            }
        }
        // Без опоры (глубина) водоросль не устоит — слизь проступает сразу, с редким шансом,
        // чтобы за один тик не перезаражать всё озеро.
        if (level.random.nextFloat() < 0.25F && WaterInfectionFence.target(level, source, pos)
                && level.getBlockState(pos).equals(water) && level.setBlockAndUpdate(pos,
                ModBlocks.TAINTED_SLUDGE.get().defaultBlockState())) {
            level.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                    pos.getX() + 0.5D, pos.getY() + 0.5D, pos.getZ() + 0.5D,
                    8, 0.25D, 0.25D, 0.25D, 0.02D);
            return true;
        }
        return false;
    }

    /** Этап B: водоросль дошла и разложилась — вода становится заражённой слизью. */
    private static boolean rotAndInfect(ServerLevel level, WaterInfectionFence.Source source, BlockPos pos, BlockState state) {
        if (!WaterInfectionFence.target(level, source, pos) || !level.getBlockState(pos).equals(state)) return false;
        BlockState above = level.getBlockState(pos.above());
        if (!WaterInfectionFence.target(level, source, pos) || !level.getBlockState(pos).equals(state)
                || !level.setBlockAndUpdate(pos, ModBlocks.TAINTED_SLUDGE.get().defaultBlockState())) {
            return false;
        }
        // Согласуем пару высокой водоросли: если обрабатывается нижняя половина —
        // верхняя теряет опору и становится водой; если верхняя — нижняя тоже снимается.
        net.minecraft.world.level.block.state.properties.DoubleBlockHalf half =
                state.is(Blocks.TALL_SEAGRASS)
                        ? state.getValue(net.minecraft.world.level.block.DoublePlantBlock.HALF)
                        : null;
        if (half == net.minecraft.world.level.block.state.properties.DoubleBlockHalf.LOWER
                && above.is(Blocks.TALL_SEAGRASS)
                && above.getValue(net.minecraft.world.level.block.DoublePlantBlock.HALF)
                        == net.minecraft.world.level.block.state.properties.DoubleBlockHalf.UPPER
                && WaterInfectionFence.target(level, source, pos.above()) && level.getBlockState(pos.above()).equals(above)) {
            level.setBlockAndUpdate(pos.above(), Blocks.WATER.defaultBlockState());
        }
        BlockState belowState = level.getBlockState(pos.below());
        if (half == net.minecraft.world.level.block.state.properties.DoubleBlockHalf.UPPER
                && belowState.is(Blocks.TALL_SEAGRASS)
                && belowState.getValue(net.minecraft.world.level.block.DoublePlantBlock.HALF)
                        == net.minecraft.world.level.block.state.properties.DoubleBlockHalf.LOWER
                && WaterInfectionFence.target(level, source, pos.below()) && level.getBlockState(pos.below()).equals(belowState)) {
            level.setBlockAndUpdate(pos.below(), Blocks.WATER.defaultBlockState());
        }
        level.sendParticles(ModParticles.BIOMASS_SPARK.get(),
                pos.getX() + 0.5D, pos.getY() + 0.5D, pos.getZ() + 0.5D,
                12, 0.3D, 0.3D, 0.3D, 0.03D);
        level.playSound(null, pos, ModSounds.HIVE_SPREAD.get(), SoundSource.BLOCKS, 0.6F, 0.85F);
        return true;
    }
}
