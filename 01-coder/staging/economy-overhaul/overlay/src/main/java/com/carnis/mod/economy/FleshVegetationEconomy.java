package com.carnis.mod.economy;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.block.entity.FleshTransitionBlockEntity;
import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;
import java.io.IOException;
import java.util.UUID;

/** Income from verified living tissue. A credit and a chunk save are not crash-atomic. */
public final class FleshVegetationEconomy {
    public record Source(BlockPos pos, BlockState state, FleshTransitionBlockEntity entity, UUID hive,
                         UUID instance, HiveEconomyData data) { }
    private record TargetKey(Object dimension, long pos) { }
    private static final java.util.Map<net.minecraft.server.MinecraftServer, java.util.Set<TargetKey>> ACTIVE = new java.util.WeakHashMap<>();
    /** Independent per-hive rolling windows bound mature-hive work without starving an initial focus. */
    private record BudgetKey(Object dimension, UUID hive) { }
    private static final class Budget { long window, nextLog; int used; Budget(long window) { this.window=window; } }
    private static final java.util.Map<net.minecraft.server.MinecraftServer, java.util.Map<BudgetKey, Budget>> BUDGETS = new java.util.WeakHashMap<>();
    public static final int MAX_BLOCKS_PER_SECOND = 20;
    private FleshVegetationEconomy() { }
    /** Called just before a world mutation, on the server thread. Budget is not a receipt. */
    public static boolean takeBudget(ServerLevel level, UUID hive) {
        if (level == null || hive == null) return false;
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        long window = Math.floorDiv(level.getGameTime(), 20L);
        var budgets = BUDGETS.computeIfAbsent(level.getServer(), ignored -> new java.util.HashMap<>());
        var budget = budgets.computeIfAbsent(new BudgetKey(level.dimension(), hive), ignored -> new Budget(window));
        if (budget.window != window) { budget.window = window; budget.used = 0; }
        if (budget.used >= MAX_BLOCKS_PER_SECOND) {
            if (level.getGameTime() >= budget.nextLog) {
                budget.nextLog = level.getGameTime() + 400L;
                CarnisMod.LOGGER.info("[CarnisEconomy] event=vegetation_throttled hive={} limit={} window_ticks=20", hive, MAX_BLOCKS_PER_SECOND);
            }
            return false;
        }
        budget.used++;
        return true;
    }
    /** Guard against same-thread callback re-entry; not a persistent plant identity. */
    public static boolean tryEnter(ServerLevel level, BlockPos target) {
        if (!level.getServer().isSameThread()) throw new IllegalStateException("server thread required");
        return ACTIVE.computeIfAbsent(level.getServer(), ignored -> new java.util.HashSet<>())
                .add(new TargetKey(level.dimension(), target.asLong()));
    }
    public static void leave(ServerLevel level, BlockPos target) {
        var active = ACTIVE.get(level.getServer());
        if (active == null || !active.remove(new TargetKey(level.dimension(), target.asLong())))
            throw new IllegalStateException("vegetation guard missing");
        if (active.isEmpty()) ACTIVE.remove(level.getServer());
    }

    public static Source capture(ServerLevel level, BlockPos pos) {
        if (level == null || pos == null || !level.isInWorldBounds(pos) || !level.hasChunkAt(pos)
                || !level.getBlockState(pos).is(ModBlocks.LIVING_FLESH.get())
                || !(level.getBlockEntity(pos) instanceof FleshTransitionBlockEntity flesh) || flesh.isRemoved()
                || !flesh.economicIdentityValid() || flesh.economicHiveId() == null || flesh.economicInstanceId() == null) return null;
        UUID hive = SeedFleshEconomy.owner(level, pos);
        if (hive == null || !hive.equals(flesh.economicHiveId())) return null;
        try {
            var data = HiveEconomyStore.attachExisting(level);
            if (data.isWriteFailed() || data.hasPendingPromotion(hive)) return null;
            return new Source(pos.immutable(), level.getBlockState(pos), flesh, hive, flesh.economicInstanceId(), data);
        } catch (IOException | IllegalStateException failure) { return null; }
    }
    public static boolean valid(ServerLevel level, Source source) {
        if (source == null || level == null || !level.hasChunkAt(source.pos()) || !level.isInWorldBounds(source.pos())
                || !source.state().equals(level.getBlockState(source.pos())) || level.getBlockEntity(source.pos()) != source.entity()
                || source.entity().isRemoved() || !source.instance().equals(source.entity().economicInstanceId())
                || !source.hive().equals(source.entity().economicHiveId()) || source.data().isWriteFailed()
                || source.data().hasPendingPromotion(source.hive())) return false;
        return source.hive().equals(SeedFleshEconomy.owner(level, source.pos()));
    }
    /** Capacity and promotion checks are repeated after the world callback. */
    public static boolean canCredit(ServerLevel level, Source source, long amount) {
        if (amount <= 0 || !valid(level, source)) return false;
        long available = source.data().available(source.hive()), held = source.data().held(source.hive());
        return held <= Long.MAX_VALUE - available && amount <= Long.MAX_VALUE - available - held;
    }
    public static boolean target(ServerLevel level, Source source, BlockPos target) {
        return valid(level, source) && DestructionFence.allowed(level, target);
    }
    /** Invoke only after verified removal/replacement. Failure after mutation never refunds/retries. */
    public static boolean credit(ServerLevel level, Source source, BlockPos target, long amount) {
        if (!canCredit(level, source, amount)) return false;
        try {
            if (!source.data().credit(source.hive(), amount)) return false;
            source.data().flushDurably();
            CarnisMod.LOGGER.info("[CarnisEconomy] event=vegetation_feeding hive={} source={} target={} amount={} balance={} world_save_atomic=false",
                    source.hive(), source.pos(), target, amount, source.data().available(source.hive()));
            return true;
        } catch (RuntimeException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=vegetation_feeding_uncertain hive={} source={} target={} reason={} world_save_atomic=false",
                    source.hive(), source.pos(), target, failure.toString());
            return false;
        }
    }
}
