package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.entity.InfectedCreeperEntity;
import com.carnis.mod.entity.InfectedSkeletonEntity;
import com.carnis.mod.entity.InfectedSpiderEntity;
import com.carnis.mod.entity.InfectedZombieEntity;
import com.carnis.mod.init.ModBlockTags;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/**
 * Зарывание заражённых мобов улья в блок плоти при приближении смерти (2026-11-29).
 *
 * <p>Лор: плоть принимает своего раба, пряча его от неминуемой гибели —
 * «уйти в мясо, чтобы пережить бой и вернуться».</p>
 *
 * <p>Кто может зарыться: любой заражённый моб улья всех вариаций —
 * заражённые зомби, скелет, паук и крипер. Игрок, ванильные мобы, мобы улья
 * прочих видов (щупальца, стражи, нексус) иной механикой не зарываются.</p>
 *
 * <p>Условия входа:
 * <ul>
 *   <li>здоровье не выше {@value #HEALTH_THRESHOLD_PERCENT}% от максимального;</li>
 *   <li>непосредственно под мобом — плотный блок улья (тег {@code carnis:hive_blocks},
 *       не блок-сущность; слизь — жидкость и для зарывания не годится);</li>
 *   <li>не в зарытом состоянии и не в откате ({@value #COOLDOWN_TICKS} тиков после выхода,
 *       считается с момента закапывания вместе с самим закапыванием).</li>
 * </ul>
 *
 * <p>Свойства зарытого состояния:
 * <ul>
 *   <li>моб неуязвим, невидим, не имеет ИИ и гравитации, стоит внутри блока плоти;</li>
 *   <li>максимум {@value #MAX_BURROW_TICKS} тиков (15 секунд);</li>
 *   <li>пока зарыт, восстанавливает совсем немного здоровья: {@value #HEAL_PER_SECOND} HP
 *       в секунду, но не выше {@value #HEAL_CAP_FRACTION_PERCENT}% от максимального;</li>
 *   <li>если блок, в который моб зарылся, сломан (или перестал быть ульем) —
 *       моб <b>автоматически выходит</b> немедленно, не дожидаясь таймера;</li>
 *   <li>при закапывании и выкапывании — эффект ломания блока
 *       ({@code levelEvent 2001}: частицы вылетающих блоковых крошек и звук разрушения).</li>
 * </ul>
 * Состояние хранится в persistent data моба и переживает перезагрузку мира;
 * серверные флаги при каждом тике зарытого состояния пере-применяются на случай
 * потери их при загрузке NBT.
 */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class BurrowEvents {
    /** Флаг зарытого состояния; читается также охотничьей целью ванильных мобов (HuntHiveGoal). */
    public static final String BURROWED = "carnis:burrowed_into_hive";
    private static final String POS_KEY = "carnis:burrow_block";
    private static final String UNTIL_KEY = "carnis:burrow_until";
    private static final String COOLDOWN_KEY = "carnis:burrow_cooldown_until";

    /** 15 секунд — максимум, сколько моб может сидеть в плоти. */
    private static final long MAX_BURROW_TICKS = 300L;
    /** Откат после выхода (вместе с самим закапыванием): 15 с + 40 с. */
    private static final long COOLDOWN_TICKS = 800L;
    /** «При смерти»: здоровье ≤ 30% от максимального. */
    private static final float HEALTH_THRESHOLD_PERCENT = 30.0F;
    /** Восстановление в зарытом состоянии: 0.5 HP (четверть сердца) в секунду… */
    private static final float HEAL_PER_SECOND = 0.5F;
    /** …но не выше 30% от максимального здоровья. */
    private static final float HEAL_CAP_FRACTION_PERCENT = 30.0F;

    private BurrowEvents() {
    }

    @SubscribeEvent
    public static void onLivingTick(LivingEvent.LivingTickEvent event) {
        if (!(event.getEntity() instanceof Mob mob) || !(mob.level() instanceof ServerLevel level)
                || level.isClientSide || mob.isDeadOrDying()) {
            return;
        }
        if (!isInfectedHiveMob(mob)) {
            return;
        }
        CompoundTag tag = mob.getPersistentData();
        if (tag.getBoolean(BURROWED)) {
            tickBurrowed(level, mob, tag);
            return;
        }
        if (mob.getHealth() > mob.getMaxHealth() * (HEALTH_THRESHOLD_PERCENT / 100.0F)) {
            return; // не при смерти — рано
        }
        if (level.getGameTime() < tag.getLong(COOLDOWN_KEY)) {
            return; // откат после прошлого выкапывания
        }
        BlockPos below = mob.blockPosition().below();
        if (!level.hasChunkAt(below)) {
            return;
        }
        BlockState state = level.getBlockState(below);
        if (!isBurrowable(level, below, state)) {
            return; // под мобом нет плотного блока улья
        }
        burrow(level, mob, below, state, tag);
    }

    /**
     * Зарыться можно в любой плотный блок улья (тег {@code carnis:hive_blocks}).
     * Проверки {@code hasBlockEntity} намеренно нет: зарывание не ломает и не меняет
     * блок — моб просто «прячется в мясо» на время (блоки плоти несут косметическую
     * блок-сущность перехода, органы — свою; ни то, ни другое зарыванием не портится).
     * Слизь (жидкость) и паутина не плотные — не годятся сами собой.
     */
    private static boolean isBurrowable(ServerLevel level, BlockPos pos, BlockState state) {
        return state.is(ModBlockTags.HIVE_BLOCKS) && state.isSolidRender(level, pos);
    }

    private static boolean isInfectedHiveMob(Mob mob) {
        return mob instanceof InfectedZombieEntity || mob instanceof InfectedSkeletonEntity
                || mob instanceof InfectedSpiderEntity || mob instanceof InfectedCreeperEntity;
    }

    private static void burrow(ServerLevel level, Mob mob, BlockPos pos, BlockState state, CompoundTag tag) {
        long now = level.getGameTime();
        tag.putBoolean(BURROWED, true);
        tag.putLong(POS_KEY, pos.asLong());
        tag.putLong(UNTIL_KEY, now + MAX_BURROW_TICKS);
        tag.putLong(COOLDOWN_KEY, now + MAX_BURROW_TICKS + COOLDOWN_TICKS);
        applyBurialFlags(mob, true);
        mob.setDeltaMovement(Vec3.ZERO);
        // Погружаем моба внутрь блока улья.
        mob.moveTo(pos.getX() + 0.5D, pos.getY() + 0.05D, pos.getZ() + 0.5D, mob.getYRot(), 0.0F);
        burst(level, pos, state);
    }

    private static void tickBurrowed(ServerLevel level, Mob mob, CompoundTag tag) {
        BlockPos pos = BlockPos.of(tag.getLong(POS_KEY));
        BlockState state = level.hasChunkAt(pos) ? level.getBlockState(pos) : null;
        boolean intact = state != null && isBurrowable(level, pos, state);
        if (!intact || level.getGameTime() >= tag.getLong(UNTIL_KEY)) {
            // Блок сломан или перестал быть ульем — выход немедленно, не дожидаясь таймера.
            emerge(level, mob, pos, state, tag);
            return;
        }
        // Пере-применяем флаги на случай загрузки из NBT без них.
        applyBurialFlags(mob, true);
        mob.setDeltaMovement(Vec3.ZERO);
        float cap = mob.getMaxHealth() * (HEAL_CAP_FRACTION_PERCENT / 100.0F);
        if (mob.getHealth() < cap && mob.tickCount % 20 == 0) {
            mob.heal(HEAL_PER_SECOND);
        }
        if (mob.tickCount % 8 == 0) {
            level.sendParticles(net.minecraft.core.particles.ParticleTypes.SMOKE,
                    pos.getX() + 0.5D, pos.getY() + 1.0D, pos.getZ() + 0.5D,
                    2, 0.2D, 0.1D, 0.2D, 0.01D);
        }
    }

    private static void emerge(ServerLevel level, Mob mob, BlockPos pos, BlockState state, CompoundTag tag) {
        tag.remove(BURROWED);
        tag.remove(POS_KEY);
        tag.remove(UNTIL_KEY);
        applyBurialFlags(mob, false);
        // Вылезаем поверх блока: если блок цел, внутри него стоять нельзя (ущерб от удушья).
        mob.moveTo(pos.getX() + 0.5D, pos.getY() + 1.0D, pos.getZ() + 0.5D, mob.getYRot(), mob.getXRot());
        mob.setDeltaMovement(Vec3.ZERO);
        burst(level, pos, state != null ? state : net.minecraft.world.level.block.Blocks.AIR.defaultBlockState());
    }

    private static void applyBurialFlags(Mob mob, boolean buried) {
        mob.setInvisible(buried);
        mob.setInvulnerable(buried);
        mob.setNoAi(buried);
        mob.setSilent(buried);
        mob.setNoGravity(buried);
    }

    /** levelEvent 2001 — «блок рассыпался»: частицы и звук ломания блока. */
    private static void burst(ServerLevel level, BlockPos pos, BlockState state) {
        int data = state.isAir() ? 0 : net.minecraft.world.level.block.Block.getId(state);
        level.levelEvent(2001, pos, data);
    }
}
