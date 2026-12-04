package com.carnis.mod.config;

import net.minecraftforge.common.ForgeConfigSpec;

public final class CarnisConfig {
    public static final Server SERVER;
    public static final ForgeConfigSpec SERVER_SPEC;

    public static final Common COMMON;
    public static final ForgeConfigSpec COMMON_SPEC;

    public static final Client CLIENT;
    public static final ForgeConfigSpec CLIENT_SPEC;

    static {
        ForgeConfigSpec.Builder serverBuilder = new ForgeConfigSpec.Builder();
        SERVER = new Server(serverBuilder);
        SERVER_SPEC = serverBuilder.build();

        ForgeConfigSpec.Builder commonBuilder = new ForgeConfigSpec.Builder();
        COMMON = new Common(commonBuilder);
        COMMON_SPEC = commonBuilder.build();

        ForgeConfigSpec.Builder clientBuilder = new ForgeConfigSpec.Builder();
        CLIENT = new Client(clientBuilder);
        CLIENT_SPEC = clientBuilder.build();
    }

    private CarnisConfig() {
    }

    /**
     * Общие (клиент+сервер) настройки: только то, что нужно обеим сторонам —
     * шансы конверсии заражения улья (резолюция владельца 2026-12-01).
     */
    public static final class Common {
        public final ForgeConfigSpec.DoubleValue infectionRareFleshChance;
        /** Retained for old configs and addons; no longer affects conversions. */
        @Deprecated public final ForgeConfigSpec.DoubleValue calcifiedToBoneRatio;

        private Common(ForgeConfigSpec.Builder builder) {
            builder.comment("Common settings, applied on both client and server.")
                    .push("common");

            builder.comment("Настройки конверсии заражения улья (правила владельца 2026-12-01).")
                    .push("infection");

            infectionRareFleshChance = builder
                    .comment("Шанс 5% превращения calcified_stone в ossified_flesh при повторном заражении; "
                            + "в остальных случаях плоть определяется адаптацией.")
                    .defineInRange("infection_rare_flesh_chance", 0.05D, 0.0D, 1.0D);

            calcifiedToBoneRatio = builder
                    .comment("Устаревшая настройка: сохраняется для совместимости, на заражение больше не влияет.")
                    .defineInRange("calcified_to_bone_ratio", 0.5D, 0.0D, 1.0D);

            builder.pop();
            builder.pop();
        }
    }

    public static final class Server {
        public final ForgeConfigSpec.IntValue infectionBlocksPerTick;
        public final ForgeConfigSpec.IntValue pulsingHeartQueueBonus;
        public final ForgeConfigSpec.IntValue digestorMaxItemsPerCycle;
        public final ForgeConfigSpec.BooleanValue debugLogging;
        public final ForgeConfigSpec.IntValue growthSuppressionRadius;
        public final ForgeConfigSpec.IntValue growthSuppressionStrength;
        public final ForgeConfigSpec.DoubleValue floraChancePercent;
        public final ForgeConfigSpec.IntValue floraLocalCap;
        public final ForgeConfigSpec.DoubleValue mossSpreadPercent;
        public final ForgeConfigSpec.IntValue hiveEyeAuraRadius;
        public final ForgeConfigSpec.BooleanValue hiveEyeBuffsEnabled;
        public final ForgeConfigSpec.BooleanValue hiveEyeDebuffsEnabled;
        public final ForgeConfigSpec.IntValue nervePillarAuraRadius;
        public final ForgeConfigSpec.BooleanValue nervePillarBuffsEnabled;
        public final ForgeConfigSpec.BooleanValue nervePillarDebuffsEnabled;
        public final ForgeConfigSpec.IntValue broodLarvaCost;
        public final ForgeConfigSpec.IntValue broodLarvaCap;
        public final ForgeConfigSpec.IntValue broodLarvaTaskRadius;
        public final ForgeConfigSpec.IntValue organMinSpacing;
        public final ForgeConfigSpec.IntValue bloodflowCost;
        public final ForgeConfigSpec.DoubleValue gastricAcidDamage;
        public final ForgeConfigSpec.DoubleValue abyssalMawBiomassMultiplier;
        public final ForgeConfigSpec.IntValue abyssalMawLarvaInterval;
        public final ForgeConfigSpec.IntValue abyssalMawLarvaCap;
        public final ForgeConfigSpec.IntValue basinSkystalkerCap;
        public final ForgeConfigSpec.IntValue allSeeingEyeRadius;
        public final ForgeConfigSpec.IntValue sentinelSpireRadius;
        public final ForgeConfigSpec.DoubleValue sentinelSpireDamage;
        public final ForgeConfigSpec.IntValue nerveDomeRadius;
        public final ForgeConfigSpec.IntValue thornWhipRadius;
        public final ForgeConfigSpec.DoubleValue thornWhipDamage;

        private Server(ForgeConfigSpec.Builder builder) {
            builder.comment("Server-side gameplay and performance settings.")
                    .push("server");

            builder.comment("Optimized infection queue settings.")
                    .push("infection_queue");

            infectionBlocksPerTick = builder
                    .comment("Maximum number of queued infection positions processed per server tick.")
                    .defineInRange("blocks_per_tick", 64, 1, 4096);

            pulsingHeartQueueBonus = builder
                    .comment("Additional queued positions a nearby Pulsing Heart may process per server tick.")
                    .defineInRange("pulsing_heart_bonus", 32, 0, 1024);

            builder.pop();

            builder.comment("Living organ settings.")
                    .push("organs");

            digestorMaxItemsPerCycle = builder
                    .comment("Maximum number of item entities a Digestor Pit may consume during one cycle.")
                    .defineInRange("digestor_max_items_per_cycle", 16, 1, 256);

            builder.pop();

            debugLogging = builder
                    .comment("Writes additional Carnis diagnostics to the server log.")
                    .define("debug_logging", false);

            growthSuppressionRadius = builder
                    .comment("Радиус сферы пожирания и увядания растительности вокруг якоря Улья (Сердца Биома / Мозгового Нексуса), в блоках.")
                    .defineInRange("growth_suppression_radius", 8, 1, 32);

            growthSuppressionStrength = builder
                    .comment("Сила подавления роста флоры: от 0 (отключено) до 100 (полное подавление).")
                    .defineInRange("growth_suppression_strength", 80, 0, 100);

            builder.comment("Natural flora growth limits.").push("flora");

            floraChancePercent = builder
                    .comment("Chance in percent for flora to appear on living flesh.")
                    .defineInRange("flora_chance_percent", 0.8D, 0.0D, 100.0D);

            floraLocalCap = builder
                    .comment("Maximum number of nearby flora blocks in a 7 by 7 by 7 area.")
                    .defineInRange("flora_local_cap", 3, 1, 16);

            mossSpreadPercent = builder
                    .comment("Chance in percent for neural moss to spread to a valid flesh support.")
                    .defineInRange("moss_spread_percent", 3.0D, 0.0D, 100.0D);

            builder.pop();

            hiveEyeAuraRadius = builder
                    .comment("Радиус действия ауры Ока Улья в блоках.")
                    .defineInRange("hive_eye_aura_radius", 16, 4, 48);

            hiveEyeBuffsEnabled = builder
                    .comment("Включает баффы существ Улья в ауре Ока.")
                    .define("hive_eye_buffs_enabled", true);

            hiveEyeDebuffsEnabled = builder
                    .comment("Включает дебаффы игроков-угроз в ауре Ока.")
                    .define("hive_eye_debuffs_enabled", true);

            nervePillarAuraRadius = builder
                    .comment("Радиус действия ауры Нервного Столба в блоках.")
                    .defineInRange("nerve_pillar_aura_radius", 8, 2, 32);

            nervePillarBuffsEnabled = builder
                    .comment("Включает регенерацию союзников Улья в ауре Нервного Столба.")
                    .define("nerve_pillar_buffs_enabled", true);

            nervePillarDebuffsEnabled = builder
                    .comment("Включает эффект утомления игроков в ауре Нервного Столба.")
                    .define("nerve_pillar_debuffs_enabled", true);

            builder.pop();

            builder.comment("Отпрыски: личинки-строители и улучшенные структуры (3.17.0).")
                    .push("brood");

            broodLarvaCost = builder
                    .comment("Сколько биомассы списывает Пульсирующее Сердце за одну личинку отпрыска. 0 — рост личинок отключён.")
                    .defineInRange("brood_larva_cost", 80, 0, 1000);

            broodLarvaCap = builder
                    .comment("Максимум живых личинок отпрыска в радиусе 48 блоков от сердца, после которого сердце их больше не порождает.")
                    .defineInRange("brood_larva_cap", 2, 0, 8);

            broodLarvaTaskRadius = builder
                    .comment("Радиус охоты личинки-отпрыска и поиска мест под структуры и мутации в блоках. Цели вне этого радиуса личинка не берётся.")
                    .defineInRange("brood_larva_task_radius", 96, 16, 192);

            organMinSpacing = builder
                    .comment("Минимальное (Чебышёв, в блоках) расстояние между органами Улья. Сердце и личинка его соблюдают; 0 отключает ограничение.")
                    .defineInRange("organ_min_spacing", 7, 0, 32);

            bloodflowCost = builder
                    .comment("Цена ритуала Кровотока у Пульсирующего Сердца (присесть + ПКМ пустой рукой) в личной биомассе. Награда: Регенерация II и Сила I на 90 секунд.")
                    .defineInRange("bloodflow_cost", 200, 25, 2000);

            gastricAcidDamage = builder
                    .comment("Урон желудочного сока за секунду пребывания (в единицах здоровья).")
                    .defineInRange("gastric_acid_damage", 2.0D, 0.0D, 10.0D);

            abyssalMawBiomassMultiplier = builder
                    .comment("Множитель биомассы, отдаваемой сердцу при переваривании моба в Бездной Пасти (базовый бассейн — 1.0).")
                    .defineInRange("abyssal_maw_biomass_multiplier", 2.0D, 1.0D, 4.0D);

            abyssalMawLarvaInterval = builder
                    .comment("Как часто Бездная Пасть порождает личинку отпрыска (в тиках; 20 = 1 секунда).")
                    .defineInRange("abyssal_maw_larva_interval", 2400, 200, 7200);

            abyssalMawLarvaCap = builder
                    .comment("Максимум личинок отпрыска в радиусе 16 блоков от Бездной Пасти.")
                    .defineInRange("abyssal_maw_larva_cap", 4, 0, 16);

            basinSkystalkerCap = builder
                    .comment("Максимум живых Небокрылов в загруженной области в пределах 32 блоков по каждой оси от купели; 0 отключает рождения. Лимит пространственный, не по владельцу улья.")
                    .defineInRange("basin_skystalker_cap", 2, 0, 32);

            allSeeingEyeRadius = builder
                    .comment("Радиус обзора, ауры и давления Всевидящего Ока в блоках.")
                    .defineInRange("all_seeing_eye_radius", 48, 8, 96);

            sentinelSpireRadius = builder
                    .comment("Радиус импульса Дозорной Иглы: урон и замедление враждебных мобов.")
                    .defineInRange("sentinel_spire_radius", 32, 4, 64);

            sentinelSpireDamage = builder
                    .comment("Урон импульса Дозорной Иглы за волну (в единицах здоровья).")
                    .defineInRange("sentinel_spire_damage", 1.5D, 0.0D, 10.0D);

            nerveDomeRadius = builder
                    .comment("Радиус ауры Нервного Купола в блоках.")
                    .defineInRange("nerve_dome_radius", 24, 4, 48);

            thornWhipRadius = builder
                    .comment("Радиус удара Шипастой Плети в блоках.")
                    .defineInRange("thorn_whip_radius", 4, 2, 12);

            thornWhipDamage = builder
                    .comment("Урон удара Шипастой Плети (в единицах здоровья).")
                    .defineInRange("thorn_whip_damage", 2.5D, 0.0D, 10.0D);

            builder.pop();
        }
    }

    public static final class Client {
        public final ForgeConfigSpec.BooleanValue veinOverlayEnabled;
        public final ForgeConfigSpec.DoubleValue veinOverlayIntensity;
        public final ForgeConfigSpec.BooleanValue phantomEyesEnabled;
        public final ForgeConfigSpec.DoubleValue phantomEyesIntensity;
        public final ForgeConfigSpec.BooleanValue hallucinationSoundsEnabled;
        public final ForgeConfigSpec.DoubleValue hallucinationSoundVolume;
        public final ForgeConfigSpec.BooleanValue atmosphericFogEnabled;
        public final ForgeConfigSpec.DoubleValue neuroSonarOpacity;

        private Client(ForgeConfigSpec.Builder builder) {
            builder.comment("Client-only presentation settings. No gameplay logic is stored here.")
                    .push("client");

            builder.comment("Procedural hallucination overlay settings.")
                    .push("hallucinations");

            veinOverlayEnabled = builder
                    .comment("Enables the procedural pulsing-vein screen overlay.")
                    .define("vein_overlay_enabled", true);

            veinOverlayIntensity = builder
                    .comment("Opacity multiplier for the procedural vein overlay.")
                    .defineInRange("vein_overlay_intensity", 1.0D, 0.0D, 1.0D);

            phantomEyesEnabled = builder
                    .comment("Enables phantom eyes at the edge of the screen.")
                    .define("phantom_eyes_enabled", true);

            phantomEyesIntensity = builder
                    .comment("Size and opacity multiplier for phantom eyes.")
                    .defineInRange("phantom_eyes_intensity", 1.0D, 0.5D, 2.0D);

            hallucinationSoundsEnabled = builder
                    .comment("Enables client-side phantom sounds triggered by server packets.")
                    .define("hallucination_sounds_enabled", true);

            hallucinationSoundVolume = builder
                    .comment("Volume multiplier for phantom hallucination sounds.")
                    .defineInRange("hallucination_sound_volume", 0.75D, 0.0D, 1.0D);

            builder.pop();

            neuroSonarOpacity = builder.comment("Neuro-resonance visor and sonar opacity, 0 to 1.")
                    .defineInRange("neuro_sonar_opacity", 0.65D, 0.0D, 1.0D);

            builder.comment("Infection atmosphere settings.")
                    .push("atmosphere");

            atmosphericFogEnabled = builder
                    .comment("Enables infection-driven atmospheric fog color and distance.")
                    .define("atmospheric_fog_enabled", true);

            builder.pop();
            builder.pop();
        }
    }
}
