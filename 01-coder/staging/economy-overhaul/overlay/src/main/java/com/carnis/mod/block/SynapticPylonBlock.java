package com.carnis.mod.block;

import com.carnis.mod.CarnisMod;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.AABB;
import org.joml.Vector3f;

/**
 * Синаптический пилон (ТЗ «ИИ мутации личинок и архитектурные структуры», 2026-11-30).
 *
 * <p>Вертикальный столб высотой 4 блока (решение Директора 2026-11-30: всегда 4),
 * который личинка-отпрыск выращивает из скопления нервного мха
 * (цель метаморфоза {@code nerve_moss}):
 * <ul>
 *   <li>Y=0 — {@link Part#BASE} (заменяет мох);</li>
 *   <li>Y=1 — {@link Part#LOWER};</li>
 *   <li>Y=2 — {@link Part#UPPER};</li>
 *   <li>Y=3 — {@link Part#CROWN}.</li>
 * </ul>
 * Часть столба задаётся свойством блока {@code part} ({@link #PART}).
 *
 * <p>Эффект: каждые {@value #AURA_PERIOD_TICKS} тиков BASE-сегмент выдаёт всем
 * членам Улья в радиусе {@value #AURA_RADIUS} блоков снадобье Скорости I
 * ({@value #AURA_DURATION_TICKS} тиков). Кого считать Ульём — решает
 * {@link NeuralMossBlock#isHive(Entity)} (сущности Улья + тег
 * {@code #carnis:hive_members}). Урон не наносится.
 *
 * <p>Пилон регистрируется в {@code HiveNetwork} (Kind.SYNAPTIC_PYLON) — личинка
 * держит дистанцию до крупных структур (куб ±4 по ТЗ), сканирование вокселей не нужно.
 */
public final class SynapticPylonBlock extends Block implements net.minecraft.world.level.block.EntityBlock {
    /** Часть пилона (ТЗ: BASE / LOWER / UPPER / CROWN). */
    public enum Part implements StringRepresentable {
        BASE("base"), LOWER("lower"), UPPER("upper"), CROWN("crown");

        private final String name;

        Part(String name) { this.name = name; }

        @Override public String getSerializedName() { return this.name; }
    }

    public static final EnumProperty<Part> PART = EnumProperty.create("part", Part.class);
    /** @deprecated имя сохранено для обратной совместимости реплики 4.1.x; используйте {@link #PART}. */
    @Deprecated
    public static final EnumProperty<Part> PYLON_PART = PART;

    /** Период, с которым BASE-сегмент подновляет ауру (2 с). */
    private static final int AURA_PERIOD_TICKS = 40;
    /** Длительность Скорости I, выдаваемой аурой (5 с — переживает паузу тиков ауры). */
    private static final int AURA_DURATION_TICKS = 100;
    /** Радиус ауры Скорости (ТЗ: 16 блоков). */
    private static final double AURA_RADIUS = 16.0D;

    public SynapticPylonBlock(BlockBehaviour.Properties properties) {
        super(properties);
        this.registerDefaultState(this.stateDefinition.any().setValue(PART, Part.BASE));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(PART);
    }

    @javax.annotation.Nullable
    @Override
    public net.minecraft.world.level.block.entity.BlockEntity newBlockEntity(
            net.minecraft.core.BlockPos pos, net.minecraft.world.level.block.state.BlockState state) {
        return new com.carnis.mod.block.entity.HiveStructureBlockEntity(pos, state);
    }

    private static final Part[] PARTS = {Part.BASE, Part.LOWER, Part.UPPER, Part.CROWN};
    @javax.annotation.Nullable
    @Override public BlockState getStateForPlacement(net.minecraft.world.item.context.BlockPlaceContext context) {
        Level level = context.getLevel(); BlockPos pos = context.getClickedPos();
        // Item placement is an unjournaled legacy path: reserve nothing implicitly.
        for (int i = 0; i < PARTS.length; i++) {
            BlockPos p = pos.above(i);
            if (level.isOutsideBuildHeight(p) || !level.hasChunkAt(p) || !level.getWorldBorder().isWithinBounds(p)
                    || !level.getBlockState(p).isAir() || level.getBlockEntity(p) != null
                    || level instanceof ServerLevel server && !com.carnis.mod.economy.DestructionFence.allowed(server,p)) return null;
        }
        return defaultBlockState();
    }
    @Override public void setPlacedBy(Level level, BlockPos pos, BlockState state,
            @javax.annotation.Nullable net.minecraft.world.entity.LivingEntity placer, net.minecraft.world.item.ItemStack stack) {
        super.setPlacedBy(level, pos, state, placer, stack);
        if (!(level instanceof ServerLevel server) || state.getValue(PART) != Part.BASE) return;
        if (!com.carnis.mod.economy.PylonWorldFence.assembleLegacy(server,pos))
            CarnisMod.LOGGER.info("[CarnisEconomy] event=pylon_item_incomplete pos={} manual_recovery=true",pos);
    }
    // --- Аура Скорости (только BASE) и индекс Улья ---

    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moving) {
        super.onPlace(state, level, pos, old, moving);
        if (!level.isClientSide && !old.is(state.getBlock()) && level instanceof ServerLevel server) {
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, true);
            if (state.getValue(PART) == Part.BASE) {
                level.scheduleTick(pos, this, AURA_PERIOD_TICKS);
            }
        }
    }

    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState next, boolean moving) {
        if (!state.is(next.getBlock()) && level instanceof ServerLevel server) {
            // Check the exact coordinate even if its PART property was changed earlier.
            com.carnis.mod.economy.SynapticPylonEconomy.removed(server, pos);
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, false);
            com.carnis.mod.economy.PylonWorldFence.cascade(server,pos,state);
        }
        super.onRemove(state, level, pos, next, moving);
    }

    @Override
    public void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (!state.is(this) || state.getValue(PART) != Part.BASE) {
            return; // сегмент перестроен/снят — аура гаснет сама
        }
        if (!com.carnis.mod.economy.PylonWorldFence.auraAllowed(level,pos)) {
            level.scheduleTick(pos, this, AURA_PERIOD_TICKS); return;
        }
        AABB area = new AABB(pos).inflate(AURA_RADIUS);
        for (LivingEntity mob : level.getEntitiesOfClass(LivingEntity.class, area,
                e -> e.isAlive() && NeuralMossBlock.isHive(e))) {
            if (mob.distanceToSqr(pos.getX() + 0.5D, pos.getY() + 0.5D, pos.getZ() + 0.5D) > AURA_RADIUS * AURA_RADIUS) {
                continue;
            }
            if (!com.carnis.mod.economy.PylonWorldFence.auraAllowed(level,pos)) break;
            mob.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SPEED, AURA_DURATION_TICKS, 0, true, false));
        }
        // A callback from an effect can replace the pylon; do not emit for a stale base.
        if (!com.carnis.mod.economy.PylonWorldFence.auraAllowed(level,pos)) {
            if (level.hasChunkAt(pos) && level.getBlockState(pos).is(this)
                    && level.getBlockState(pos).getValue(PART) == Part.BASE) level.scheduleTick(pos,this,AURA_PERIOD_TICKS);
            return;
        }
        level.sendParticles(new DustParticleOptions(new Vector3f(0.45F, 0.9F, 0.55F), 0.9F),
                pos.getX() + 0.5D, pos.getY() + 1.0D, pos.getZ() + 0.5D,
                3, 0.3D, 0.6D, 0.3D, 0.02D);
        level.scheduleTick(pos, this, AURA_PERIOD_TICKS);
    }
}
