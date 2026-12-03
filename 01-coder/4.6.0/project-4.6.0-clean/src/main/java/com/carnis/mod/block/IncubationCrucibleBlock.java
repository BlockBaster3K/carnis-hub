package com.carnis.mod.block;

import com.carnis.mod.CarnisMod;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.util.StringRepresentable;

/**
 * Инкубационный котёл (ТЗ «ИИ мутации личинок и архитектурные структуры», 2026-11-30) —
 * {@code incubation_crucible}.
 *
 * <p>Чаша 3×3, которую личинка-отпрыск выращивает из скопления пустул
 * (цель метаморфоза {@code pustule_cluster}). По конвенции Artist (раздел 2.3):
 * <ul>
 *   <li>{@link Part#RIM} — борт: модель смотрит на ЮГ (+z), {@code facing} =
 *       внешняя нормаль парапета (south→0, west→90, north→180, east→270);</li>
 *   <li>{@link Part#CORNER} — угол: модель занимает ВОСТОК+ЮГ, {@code facing} =
 *       первая стенка (east→0, south→90, west→180, north→270);</li>
 *   <li>{@link Part#FLOOR} — заглубленное дно (4.2 вокселя), без поворота.</li>
 * </ul>
 *
 * <p>Сборка котлована (делает личинка, замена единой пустулы): все 8 бортов —
 * RIM/CORNER, центр — источник желудочного сока вровень с краем. FLOOR в этой
 * схеме не ставится (центр отдан под сок по решению Директора 2026-11-30,
 * «кольцо бортового блока + центр 1×1 источник сока»); вариант {@code part=floor}
 * в blockstate присутствует для полноты ресурсов и возможных котлов 5×5.
 *
 * <p>Котёл регистрируется в {@code HiveNetwork} (Kind.INCUBATION_CRUCIBLE) и
 * включается в реестр желудочных бассейнов ({@code CarnisWorldData}) тем же
 * образом, что и желудочная купель: переваривание, Амальгама, Плоторождённые
 * и Небокрылы рождаются из обоих структур равноправно.
 */
public final class IncubationCrucibleBlock extends Block implements net.minecraft.world.level.block.EntityBlock {

    @javax.annotation.Nullable
    @Override
    public net.minecraft.world.level.block.entity.BlockEntity newBlockEntity(
            net.minecraft.core.BlockPos pos, net.minecraft.world.level.block.state.BlockState state) {
        return new com.carnis.mod.block.entity.HiveStructureBlockEntity(pos, state);
    }

    /** Часть котлована: RIM — борт, CORNER — угол, FLOOR — дно. */
    public enum Part implements StringRepresentable {
        RIM("rim"), CORNER("corner"), FLOOR("floor");

        private final String name;

        Part(String name) { this.name = name; }

        @Override public String getSerializedName() { return this.name; }
    }

    public static final EnumProperty<Part> PART = EnumProperty.create("part", Part.class);
    public static final DirectionProperty FACING = DirectionProperty.create("facing", Direction.Plane.HORIZONTAL);

    public IncubationCrucibleBlock(BlockBehaviour.Properties properties) {
        super(properties);
        this.registerDefaultState(this.stateDefinition.any()
                .setValue(PART, Part.RIM)
                .setValue(FACING, Direction.NORTH));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(PART, FACING);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        // Орнаментальная установка игроком: борт смотрит наружу «от игрока».
        return defaultBlockState()
                .setValue(PART, Part.RIM)
                .setValue(FACING, context.getHorizontalDirection().getOpposite());
    }

    @Override
    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState old, boolean moving) {
        super.onPlace(state, level, pos, old, moving);
        if (!old.is(state.getBlock()) && level instanceof net.minecraft.server.level.ServerLevel server) {
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, true);
        }
    }

    @Override
    public void onRemove(BlockState state, Level level, BlockPos pos, BlockState next, boolean moving) {
        if (!state.is(next.getBlock()) && level instanceof net.minecraft.server.level.ServerLevel server) {
            com.carnis.mod.world.HiveNetwork.observe(server, pos, state, false);
        }
        super.onRemove(state, level, pos, next, moving);
    }
}
