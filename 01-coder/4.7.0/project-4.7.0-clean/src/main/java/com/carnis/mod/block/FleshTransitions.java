package com.carnis.mod.block;

import com.carnis.mod.init.ModBlocks;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;

/**
 * «Переход плоти» (модель по ТЗ владельца, 2026-11-23).
 *
 * <p><b>Что это.</b> Переход — это НЕ отдельный блок и не рецепт, а
 * состояние самого блока плоти, видимое только гранями. Если блок плоти
 * стоит рядом с блоком плоти более высокого тира, грани, обращённые к
 * этому соседу, принимают облик более высокого тира:
 * <ul>
 *   <li>«лицевая» грань (напрямую обращённая к старшему тире) полностью
 *   копирует текстуру соседа, 1:1, без перекрасов;</li>
 *   <li>четыре «рёберные» грани, примыкающие к лицевой, покрываются
 *   плавной кромкой той же высоты, что растительность на боковых гранях
 *   дёрна (~25 % грани, 4 из 16 игровых пикселей), по текстуре соседа.</li>
 * </ul>
 *
 * <p><b>Кто уступает.</b> Всегда младший тир: окостенелая (4) &gt;
 * огнеупорная (3) &gt; живая (2) &gt; сожжённая (1). Несколько старших
 * соседей сразу (живая плот между окостенелой и огнеупорной) — переходы
 * накладываются на все затронутые грани одновременно, каждая грань
 * считается независимо от остальных.
 *
 * <p><b>1:1 с соседом.</b> Текстура перехода совпадает с пикселями блока,
 * с которым плоть соприкасается: лицевая грань и кромка используют те же
 * файлы {@code <tier>_<variant>.png} и их альфа-градиентные копии
 * {@code <tier>_fade_v<variant>.png}. Выбор варианта (0..3) детерминирован
 * позицией соседа: он всегда совпадает между лицевой гранью и кромками
 * одного перехода. Ограничение: рендерер не знает, какой именно из четырёх
 * «равных» вариантов blockstate выстраивал бы игра для соседа (варианты
 * живут списком и выбираются динамически); поэтому 1:1 гарантирован
 * относительно канонического варианта, выбранного хешем позиции, — это
 * ограничение зафиксировано в вердикте Ревизора.
 */
public final class FleshTransitions {
    private FleshTransitions() { }

    /** 1 — сожжённая, 2 — живая, 3 — огнеупорная, 4 — окостенелая; 0 — не плоть. */
    public static int fleshRank(BlockState state) {
        if (state.is(ModBlocks.CHARRED_FLESH.get())) return 1;
        if (state.is(ModBlocks.LIVING_FLESH.get())) return 2;
        if (state.is(ModBlocks.FIREPROOF_FLESH.get())) return 3;
        if (state.is(ModBlocks.OSSIFIED_FLESH.get())) return 4;
        return 0;
    }

    private static final String[] TIER_NAMES = { null, "charred_flesh", "living_flesh",
            "fireproof_flesh", "ossified_flesh" };

    /** Каноническое имя файла текстуры варианта тира (64×64). */
    public static String faceTexture(int rank, int variant) {
        return "textures/block/" + TIER_NAMES[rank] + "_" + variant + ".png";
    }

    /** Имя файла альфа-градиентной копии (плавная кромка, привязана к верху изображения). */
    public static String fadeTexture(int rank, int variant) {
        return "textures/block/" + TIER_NAMES[rank] + "_fade_v" + variant + ".png";
    }

    /**
     * Тир господствующего соседа в направлении {@code d} либо 0.
     * Господствующим считается только старший тир: равный и младший не влияют.
     */
    public static int dominantTier(Level level, BlockPos pos, Direction d, int ownRank) {
        BlockState neighbor = level.getBlockState(pos.relative(d));
        int rank = fleshRank(neighbor);
        return rank > ownRank ? rank : 0;
    }

    /**
     * Детерминированный выбор варианта (0..3) по позиции. Совпадает между
     * лицевой гранью и кромками одного перехода и не «плавает» при
     * перестроении чанков.
     */
    public static int variantOf(BlockPos pos) {
        long h = 73856093L * pos.getX() ^ 19349663L * pos.getY() ^ 83492791L * pos.getZ();
        h ^= h >>> 13;
        h *= 1274126177L;
        h ^= h >>> 16;
        return (int) Math.floorMod(h, 4L);
    }

    /** Четыре грани, примыкающие к грани с нормалью {@code d} (не параллельные ей). */
    public static Direction[] perpendiculars(Direction d) {
        Direction[] out = new Direction[4];
        int n = 0;
        for (Direction p : Direction.values()) {
            if (p.getAxis() != d.getAxis()) out[n++] = p;
        }
        return out;
    }
}
