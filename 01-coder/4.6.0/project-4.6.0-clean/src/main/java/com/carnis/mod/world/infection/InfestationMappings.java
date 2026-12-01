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
    /*
     * 2026-12-01, финальная резолюция владельца:
     * — редкий шанс и костяная доля камня — в Common-конфиге
     *   (carnis-common.toml): infection_rare_flesh_chance = 0.05,
     *   calcified_to_bone_ratio = 0.5;
     * — плоть по адаптации: по умолчанию живая; если активна термическая
     *   адаптация (FIRE >= порога, т.е. в системе Улья активна защита от
     *   огня) — fireproof_flesh; если активна боевая адаптация защиты
     *   (MELEE/RANGED/EXPLOSIVE >= порога) — ossified_flesh; charred_flesh
     *   в генерации не участвует никогда;
     * — порог «активна» = 300 очков: та же отметка, на которой
     *   damageMitigation достигает 0.5 и VERY_HIGH_FIRE_ADAPTATION.
     * PILLARING (строительство игрока) и DARK (тьма) защите/окостенению
     * не относятся и по адаптации НЕ дают окремнелую плоть.
     */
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

    private static boolean adaptationActive(long points) {
        return points >= ADAPTATION_ACTIVE_THRESHOLD;
    }

    private static long combatAdaptation(CarnisWorldData data) {
        return Math.max(data.getAdaptation(CarnisWorldData.AdaptationType.MELEE),
                Math.max(data.getAdaptation(CarnisWorldData.AdaptationType.RANGED),
                        data.getAdaptation(CarnisWorldData.AdaptationType.EXPLOSIVE)));
    }

    /**
     * Какая плоть спавнится Улём (directive владельца 2026-12-01):
     * по умолчанию живая; термическая адаптация → fireproof; боевая
     * адаптация защиты/окостенения → ossified. Конtexto worldgen без
     * ServerLevel (data == null) — живая (адаптации не прочитать).
     */
    public static BlockState fleshFor(@Nullable CarnisWorldData data) {
        if (data == null) return ModBlocks.LIVING_FLESH.get().defaultBlockState();
        if (adaptationActive(data.getAdaptation(CarnisWorldData.AdaptationType.FIRE))) {
            return ModBlocks.FIREPROOF_FLESH.get().defaultBlockState();
        }
        if (adaptationActive(combatAdaptation(data))) {
            return ModBlocks.OSSIFIED_FLESH.get().defaultBlockState();
        }
        return ModBlocks.LIVING_FLESH.get().defaultBlockState();
    }

    /**
     * Цель заражения блока по правилам владельца (2026-12-01), применяется
     * в момент заражения. Редкий шанс и костяная доля — из общего конфига.
     * Незнакомые семейства превращаются в плоть по адаптации.
     */
    public static BlockState conversionTarget(@Nullable CarnisWorldData data, RandomSource random, BlockState host) {
        float rare = CarnisConfig.COMMON.infectionRareFleshChance.get().floatValue();
        float toBone = CarnisConfig.COMMON.calcifiedToBoneRatio.get().floatValue();
        InfestationMappings.Family family = familyOf(host);
        Block mapped = blockOf(family);
        if (mapped == null) return fleshFor(data);
        switch (family) {
            case DIRT:
                if (random.nextFloat() < rare) return fleshFor(data);
                break;
            case STONE:
                if (random.nextFloat() < rare) {
                    return random.nextFloat() < toBone
                            ? ModBlocks.POROUS_BONE_BLOCK.get().defaultBlockState()
                            : fleshFor(data);
                }
                break;
            case BONE:
                if (random.nextFloat() < rare) {
                    return ModBlocks.OSSIFIED_FLESH.get().defaultBlockState();
                }
                break;
            default:
                break;
        }
        return mapped.defaultBlockState();
    }
}
