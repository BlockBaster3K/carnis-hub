package com.carnis.mod.block.entity;

import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Блок-сущность перехода плоти. Состояния не имеет: она существует
 * исключительно ради того, чтобы у неё и, соответственно, у всех четырёх
 * блоков плоти был клиентский рендерер грани (см.
 * {@code client/renderer/FleshTransitionRenderer}).
 *
 * <p>Само состояние «перехода» вычисляется каждый кадр из текущего мира
 * (соседи решают всё), поэтому ни тикать, ни синхронизировать ничего не нужно:
 * сменился сосед — грань нарисовалась иначе уже в следующем кадре.
 */
public final class FleshTransitionBlockEntity extends BlockEntity {
    // Paid, explicitly sourced seeding and buffer reinfection bind this identity.
    // The instance is also the durable operation transaction ID.
    private com.carnis.mod.economy.HiveNodeIdentity economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.unboundBlock();
    public boolean economicIdentityValid() { return economicIdentity.isValid(); }
    public java.util.UUID economicHiveId() { return economicIdentity.hive(); }
    public java.util.UUID economicInstanceId() { return economicIdentity.instance(); }
    public boolean bindEconomicIdentity(java.util.UUID hive, java.util.UUID transaction) {
        if (!economicIdentity.bind(hive, transaction)) return false;
        setChanged(); return true;
    }
    @Override protected void saveAdditional(net.minecraft.nbt.CompoundTag tag) {
        super.saveAdditional(tag); economicIdentity.write(tag);
    }
    @Override public void load(net.minecraft.nbt.CompoundTag tag) {
        super.load(tag); economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.readBlock(tag);
    }

    public FleshTransitionBlockEntity(BlockPos pos, BlockState state) {
        super(com.carnis.mod.init.ModBlockEntities.FLESH_TRANSITION.get(), pos, state);
    }

    /**
     * 3.18.4: клиентский кэш рёбер перехода (рендер-путь). Ничего не
     * сохраняется и не синхронизируется: сосед меняется редко и плавно,
     * а рисовать переход стоит дорого — считаем не каждый кадр, а раз на
     * корзину в 8 клиентских тиков (~0.4 с визуального запаздывания).
     */
    private transient long cacheBucket = -1L;
    private transient final int[] cacheTiers = new int[6];
    private transient final int[] cacheVariants = new int[6];

    public long fleshTransitionCacheBucket() { return cacheBucket; }

    public void putFleshTransitionCache(long bucket, int[] tiers, int[] variants) {
        this.cacheBucket = bucket;
        System.arraycopy(tiers, 0, cacheTiers, 0, 6);
        System.arraycopy(variants, 0, cacheVariants, 0, 6);
    }

    public int[] fleshTransitionTiers() { return cacheTiers; }

    public int[] fleshTransitionVariants() { return cacheVariants; }
}
