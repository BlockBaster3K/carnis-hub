package com.carnis.mod.block.entity;

import com.carnis.mod.init.ModBlockEntities;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Маркерная блок-сущность «структур Улья» — пилон, котёл, рёберный бастион,
 * споровые жгуты (голова и тело).
 *
 * <p>В исходной версии блок-сущность была только рендер-маркером. В staging
 * сегменты оплаченных пилона и бастиона, а также буферные блоки хранят экономическую идентичность.
 * {@code HiveStructureRenderer} дорисовывает
 * эмиссивный циан-шов ({@code *_glowmask.png}) в полный яркость поверх
 * статичной модели. Базовая модель блока при этом остаётся видимой
 * ({@code getRenderShape} — MODEL, ванильный путь), как у
 * {@code FleshBlock}/{@code FleshBulbBlock}.
 *
 * <p>5 блоков делят один тип блок-сущности (паттерн {@code FLESH_TRANSITION}).
 */
public final class HiveStructureBlockEntity extends BlockEntity {
    // This renderer BE is shared by many blocks. Only explicitly supported structures/buffers may bind;
    // unbound BEs write no identity tags and corrupt tags are retained.
    private com.carnis.mod.economy.HiveNodeIdentity economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.unboundBlock();
    public boolean economicIdentityValid() { return economicIdentity.isValid(); }
    public java.util.UUID economicHiveId() { return economicIdentity.hive(); }
    public java.util.UUID economicInstanceId() { return economicIdentity.instance(); }
    public boolean bindEconomicPylon(java.util.UUID hive, java.util.UUID instance) {
        var state = getBlockState();
        if (!state.is(com.carnis.mod.init.ModBlocks.SYNAPTIC_PYLON.get())
                || !economicIdentity.bind(hive, instance)) return false;
        setChanged(); return true;
    }
    public boolean bindEconomicRib(java.util.UUID hive, java.util.UUID instance) {
        if (!getBlockState().is(com.carnis.mod.init.ModBlocks.RIB_BARRICADE.get())
                || !economicIdentity.bind(hive, instance)) return false;
        setChanged(); return true;
    }
    /** Only the five buffer block types can receive a tissue transaction identity. */
    public boolean bindEconomicBuffer(java.util.UUID hive, java.util.UUID transaction) {
        var state = getBlockState();
        if (!(state.is(com.carnis.mod.init.ModBlocks.VEINED_SOIL.get())
                || state.is(com.carnis.mod.init.ModBlocks.CALCIFIED_STONE.get())
                || state.is(com.carnis.mod.init.ModBlocks.POROUS_BONE_BLOCK.get())
                || state.is(com.carnis.mod.init.ModBlocks.NECROTIC_LOG.get())
                || state.is(com.carnis.mod.init.ModBlocks.SPORE_MEMBRANE_LEAVES.get()))
                || !economicIdentity.bind(hive, transaction)) return false;
        setChanged(); return true;
    }
    @Override protected void saveAdditional(net.minecraft.nbt.CompoundTag tag) { super.saveAdditional(tag); economicIdentity.write(tag); }
    @Override public void load(net.minecraft.nbt.CompoundTag tag) { super.load(tag); economicIdentity = com.carnis.mod.economy.HiveNodeIdentity.readBlock(tag); }

    public HiveStructureBlockEntity(BlockPos pos, BlockState state) {
        super(ModBlockEntities.HIVE_STRUCTURE.get(), pos, state);
    }
}
