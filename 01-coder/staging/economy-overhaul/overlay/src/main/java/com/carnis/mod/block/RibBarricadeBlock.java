package com.carnis.mod.block;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.init.ModDamageTypes;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.TagKey;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.FenceBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Рёберный бастион (ТЗ «ИИ мутации личинок и архитектурные структуры», 2026-11-30) —
 * {@code rib_barricade}.
 *
 * <p>Ребристый забор из органики Улья, который личинка-отпрыск выращивает
 * из скопления сухожильных шипов (цель метаморфоза {@code sinew_spikes}).
 * Наследуется от {@link FenceBlock}: свойства {@code north}/{@code east}/
 * {@code south}/{@code west} работают как «динамическое натяжение струн» —
 * соединения подтягиваются при установке и соседских обновлениях.
 * Высота стойки — 24 вокселя (как у ванильного забора, 1.5 блока).
 *
 * <p>Механика контакта (ТЗ): существо, <b>не</b> состоящее в теге
 * {@code #carnis:hive_mobs} ({@link #HIVE_MOBS}), получает Замедление IV
 * (Slowness IV, амплификатор 3) и 4.0 единицы урона; урон проходит сквозь
 * броню (тип урона {@code carnis:rib_barricade} входит в тег
 * {@code minecraft:bypasses_armor}). Урон наносится не чаще, чем раз в
 * {@value #DAMAGE_INTERVAL_TICKS} тиков на существо (хранится в persistentData),
 * замедление освежается каждый тик контакта. Члены Улья не страдают.
 *
 * <p>В {@code #minecraft:fences} бастион сознательно НЕ входит (решение
 * Директора): стыковка «ребро-к-ребру» обеспечена перегрузкой
 * {@link #connectsTo(BlockState, boolean, Direction)}; с деревянными заборами
 * бастион не соединяется, с твёрдыми блоками (плоть) — соединяется по faceSturdy.
 */
public class RibBarricadeBlock extends FenceBlock implements net.minecraft.world.level.block.EntityBlock {
    /** Тег сущностей Улья (ТЗ: {@code #carnis:hive_mobs}); ссылается на {@code #carnis:hive_members}. */
    public static final TagKey<EntityType<?>> HIVE_MOBS = TagKey.create(Registries.ENTITY_TYPE,
            new ResourceLocation(CarnisMod.MOD_ID, "hive_mobs"));

    private static final String LAST_HURT_TICK = "carnis:rib_barricade_hurt_tick";

    /** ТЗ: урон 4.0, пробивает броню. */
    public static final float CONTACT_DAMAGE = 4.0F;
    /** Не чаще раза в секунду на существо. */
    private static final int DAMAGE_INTERVAL_TICKS = 20;

    @javax.annotation.Nullable
    @Override
    public net.minecraft.world.level.block.entity.BlockEntity newBlockEntity(
            net.minecraft.core.BlockPos pos, net.minecraft.world.level.block.state.BlockState state) {
        return new com.carnis.mod.block.entity.HiveStructureBlockEntity(pos, state);
    }

    public RibBarricadeBlock(BlockBehaviour.Properties properties) {
        super(properties);
    }

    /**
     * Стыковка «ребро-к-ребру» без тега {@code #minecraft:fences}. Ванильный
     * {@code isSameFence} без тега вернул бы false; здесь бастион соединяется
     * сам с собой, а дальше логика — как у любого забора (fence gate'ы и
     * твёрдые блоки по faceSturdy).
     */
    @Override
    public boolean connectsTo(BlockState state, boolean isSideSolid, Direction direction) {
        return state.is(this) || super.connectsTo(state, isSideSolid, direction);
    }

    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moving) {
        super.onPlace(state, level, pos, old, moving);
        if (!old.is(state.getBlock()) && level instanceof ServerLevel server) {
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, true);
        }
    }

    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState next, boolean moving) {
        if (!state.is(next.getBlock()) && level instanceof ServerLevel server) {
            com.carnis.mod.economy.RibEconomy.removed(server, pos);
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, false);
        }
        super.onRemove(state, level, pos, next, moving);
    }

    @Override
    public void entityInside(BlockState state, Level level, BlockPos pos, Entity entity) {
        super.entityInside(state, level, pos, entity);
        if (level.isClientSide) return;
        if (!(level instanceof ServerLevel server) || !(entity instanceof LivingEntity living) || !living.isAlive()) return;
        if (!com.carnis.mod.economy.RibContactFence.allowed(server,pos)) return;
        if (isHiveMob(entity)) return; // свои проходят свободно

        // Замедление IV (амплификатор 3), освежается, пока существо в блоке.
        living.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 60, 3, true, false));

        // The slow-effect callback may have changed this segment or the journal.
        if (!com.carnis.mod.economy.RibContactFence.allowed(server,pos)) return;
        // Урон не чаще раза в секунду на существо (даже если в бастионе застряло несколько клеток).
        long now = level.getGameTime();
        var data = entity.getPersistentData();
        if (data.contains(LAST_HURT_TICK) && now - data.getLong(LAST_HURT_TICK) < DAMAGE_INTERVAL_TICKS) {
            return;
        }
        data.putLong(LAST_HURT_TICK, now);
        living.hurt(ModDamageTypes.ribBarricade(level), CONTACT_DAMAGE);
    }

    private static boolean isHiveMob(Entity entity) {
        return entity.getType().is(HIVE_MOBS) || NeuralMossBlock.isHive(entity);
    }
}
