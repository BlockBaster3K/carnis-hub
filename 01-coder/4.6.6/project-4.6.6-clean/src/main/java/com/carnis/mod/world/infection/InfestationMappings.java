package com.carnis.mod.world.infection;

import com.carnis.mod.init.ModBlocks;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.BlockTags;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.registries.ForgeRegistries;

import com.carnis.mod.config.CarnisConfig;
import com.carnis.mod.world.CarnisWorldData;
import net.minecraft.util.RandomSource;

import javax.annotation.Nullable;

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
 *   <li>{@code veined_soil}, {@code calcified_stone} и
 *       {@code porous_bone_block} заражаются повторно и превращаются в плоть;
 *       некротическая древесина и споровая крона остаются терминальными;</li>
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
    /* FIRE и максимальная из MELEE/RANGED/EXPLOSIVE активны с 300 очков.
     * При двух активных побеждает большее значение, при равенстве — FIRE. */
    /** Порог «адаптация активна» (очки). */
    public static final long ADAPTATION_ACTIVE_THRESHOLD = 300L;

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

    /** Три буферных блока, которые могут стать плотью при повторном заражении. */
    public static boolean isReinfectableBuffer(BlockState state) {
        return state.is(ModBlocks.VEINED_SOIL.get())
                || state.is(ModBlocks.CALCIFIED_STONE.get())
                || state.is(ModBlocks.POROUS_BONE_BLOCK.get());
    }

    /** Эти два буферных блока больше не преобразуются Улём. */
    public static boolean isTerminalBuffer(BlockState state) {
        return state.is(ModBlocks.NECROTIC_LOG.get())
                || state.is(ModBlocks.SPORE_MEMBRANE_LEAVES.get());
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

    private static boolean adaptationActive(long points) {
        return points >= ADAPTATION_ACTIVE_THRESHOLD;
    }

    private static long combatAdaptation(CarnisWorldData data) {
        return Math.max(data.getAdaptation(CarnisWorldData.AdaptationType.MELEE),
                Math.max(data.getAdaptation(CarnisWorldData.AdaptationType.RANGED),
                        data.getAdaptation(CarnisWorldData.AdaptationType.EXPLOSIVE)));
    }

    /** Плоть по преобладающей активной адаптации; при равенстве побеждает FIRE. */
    public static BlockState fleshFor(@Nullable CarnisWorldData data) {
        if (data == null) return ModBlocks.LIVING_FLESH.get().defaultBlockState();
        long fire = data.getAdaptation(CarnisWorldData.AdaptationType.FIRE);
        long combat = combatAdaptation(data);
        if (adaptationActive(fire) && (!adaptationActive(combat) || fire >= combat)) {
            return ModBlocks.FIREPROOF_FLESH.get().defaultBlockState();
        }
        if (adaptationActive(combat)) {
            return ModBlocks.OSSIFIED_FLESH.get().defaultBlockState();
        }
        return ModBlocks.LIVING_FLESH.get().defaultBlockState();
    }

    /**
     * Первичное заражение семейства даёт буфер. При повторном заражении
     * земля становится плотью по адаптации, пористая кость — окостенелой,
     * порода — окостенелой с отдельным шансом, иначе плотью по адаптации.
     */
    public static BlockState conversionTarget(@Nullable CarnisWorldData data, RandomSource random, BlockState host) {
        if (host.is(ModBlocks.POROUS_BONE_BLOCK.get())) {
            return ModBlocks.OSSIFIED_FLESH.get().defaultBlockState();
        }
        if (host.is(ModBlocks.CALCIFIED_STONE.get())) {
            if (random.nextFloat() < CarnisConfig.COMMON.infectionRareFleshChance.get().floatValue()) {
                return ModBlocks.OSSIFIED_FLESH.get().defaultBlockState();
            }
            return fleshFor(data);
        }
        if (host.is(ModBlocks.VEINED_SOIL.get())) return fleshFor(data);
        if (isTerminalBuffer(host)) return host;
        Block mapped = blockOf(familyOf(host));
        return mapped == null ? fleshFor(data) : mapped.defaultBlockState();
    }

}
