package com.carnis.mod.world.infection;

import com.carnis.mod.init.ModBlocks;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.registries.ForgeRegistries;

/**
 * Семейства блоков для заражения Улём и блоки «Буферной зоны» 4.5.0
 * (правила владельца 2026-12-01).
 *
 * <p>Правила:
 * <ul>
 *   <li>булыжник, гравий, камень и любые породы камня (гранит, диорит,
 *       андезит, глубинный сланец) и кирпич → {@code calcified_stone};</li>
 *   <li>земля: дёрн, тропинка, мицелий, пашня, грязь, мох →
 *       {@code veined_soil};</li>
 *   <li>любая древесина (логи, стволы, грибница, доски) →
 *       {@code necrotic_log};</li>
 *   <li>любая листва → {@code spore_membrane_leaves};</li>
 *   <li>костяной блок и кальцит → {@code porous_bone_block};</li>
 *   <li>перечисленные блоки Буферной зоны — «не заражать заново»: у всех
 *       семейств целевой блок совпадает с самим блоком (см. {@link #selfMapping}).
 *       Явно запрещено владельцем заражать заново и «оставить»: некротическая
 *       древесина и споровая крона; остальные три — то же правило через
 *       семейства (превращение в сам себя бессмысленно и сжигало бы биомассу);</li>
 *   <li>флора на эти пять блоков не ставится (см. {@link #isFloraSupportAllowed}).</li>
 * </ul>
 *
 * <p>Семейство выбирается сначала тегами ({@code leaves}, {@code logs},
 * {@code base_stone_*}), затем подстрокой пути реестра (нижним регистром).
 * Порядок проверок важен: листва → древесина → кость → камень → земля
 * (например, {@code mossy_cobblestone} — камень, а не мох; {@code mud_bricks} —
 * кирпич, т.е. камень, а не грязь).
 */
public final class InfestationMappings {
    /** Редкий шанс «перерождения» заражения (правила 3–5 владельца): 5%. */
    public static final float RARE_FLESH_CHANCE = 0.05F;

    private InfestationMappings() { }

    public enum Family { NONE, STONE, DIRT, WOOD, LEAVES, BONE }

    /** Семейство блока; {@link Family#NONE} — незнакомое (цель заражения — плоть). */
    public static Family familyOf(BlockState state) {
        Block block = state.getBlock();
        if (state.is(BlockTags.LEAVES)) return Family.LEAVES;
        ResourceLocation key = ForgeRegistries.BLOCKS.getKey(block);
        String path = key != null ? key.getPath().toLowerCase(java.util.Locale.ROOT) : "";
        if (state.is(BlockTags.LOGS) || containsAny(path, "planks", "log", "wood", "stem", "hyphae")) {
            return Family.WOOD;
        }
        if (containsAny(path, "bone_block", "calcite")) {
            return Family.BONE;
        }
        if (state.is(BlockTags.BASE_STONE_OVERWORLD) || state.is(BlockTags.BASE_STONE_NETHER)
                || containsAny(path, "stone", "cobble", "gravel", "brick", "basalt", "granite",
                "diorite", "andesite", "deepslate", "tuff", "blackstone", "end_stone")) {
            return Family.STONE;
        }
        if (containsAny(path, "dirt", "grass_block", "podzol", "mycelium", "farmland", "path",
                "moss", "mud", "rooted", "coarse")) {
            return Family.DIRT;
        }
        return Family.NONE;
    }

    /** Базовая цель заражения для семейства (без редких «перерождений»); null для NONE. */
    public static Block blockOf(Family family) {
        return switch (family) {
            case STONE -> ModBlocks.CALCIFIED_STONE.get();
            case DIRT -> ModBlocks.VEINED_SOIL.get();
            case WOOD -> ModBlocks.NECROTIC_LOG.get();
            case LEAVES -> ModBlocks.SPORE_MEMBRANE_LEAVES.get();
            case BONE -> ModBlocks.POROUS_BONE_BLOCK.get();
            default -> null;
        };
    }

    /** Любой из пяти блоков «Буферной зоны». */
    public static boolean isBufferZone(BlockState state) {
        return state.is(ModBlocks.CALCIFIED_STONE.get())
                || state.is(ModBlocks.VEINED_SOIL.get())
                || state.is(ModBlocks.NECROTIC_LOG.get())
                || state.is(ModBlocks.SPORE_MEMBRANE_LEAVES.get())
                || state.is(ModBlocks.POROUS_BONE_BLOCK.get());
    }

    /**
     * «Заражать бессмысленно»: цель семейства совпадает с самим блоком
     * (все пять блоков Буферной зоны). Такие блоки исключаются из заражения
     * целиком — превращение в самих себя сжигало бы биомассу без эффекта.
     * Явно запрещено владельцем и покрывает его список: некротическая
     * древесина и споровая крона; три остальных — то же семейство назад.
     */
    public static boolean selfMapping(BlockState state) {
        Family family = familyOf(state);
        if (family == Family.NONE) return false;
        Block mapped = blockOf(family);
        return mapped != null && state.is(mapped);
    }

    /** Поддержка для флоры разрешена: на пяти блоках Буферной зоны флора не спавнится. */
    public static boolean isFloraSupportAllowed(BlockState support) {
        return !isBufferZone(support);
    }

    private static boolean containsAny(String path, String... needles) {
        for (String needle : needles) {
            if (path.contains(needle)) return true;
        }
        return false;
    }
}
