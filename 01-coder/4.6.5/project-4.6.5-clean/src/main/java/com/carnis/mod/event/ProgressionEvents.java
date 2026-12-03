package com.carnis.mod.event;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.capability.biomass.PlayerBiomassCapability;
import com.carnis.mod.capability.biomass.PlayerBiomassEvents;
import com.carnis.mod.infection.PlayerInfectionManager;
import com.carnis.mod.init.ModDamageSources;
import com.carnis.mod.init.ModItems;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.LivingDeathEvent;
import net.minecraftforge.event.entity.player.PlayerInteractEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Прогрессия Карнис: дерево достижений и биомасс-награды за вехи.
 *
 * <p>Достижения дерева объявляются данными (datapack). Часть из них выдаётся
 * ванильным движком (inventory_changed / consume_item / player_killed_entity /
 * recipe_crafted), часть — отсюда ({@code minecraft:impossible}): стадии
 * заражения, гибель от органического поглощения, рождение Нексуса у
 * Пульсирующего Сердца и посещение Заброшенных пещер.
 *
 * <p>Каждое достижение дерева один раз приносит игроку биомассу:
 * task — 25, goal — 50, challenge — 100. Награда фиксируется флагом в
 * persistent data игрока ({@code carnis:bm_reward_<id>}), поэтому повторно
 * не выдаётся и задним числом выдаётся один раз при входе в игру.
 */
@Mod.EventBusSubscriber(modid = CarnisMod.MOD_ID, bus = Mod.EventBusSubscriber.Bus.FORGE)
public final class ProgressionEvents {
    private static final ResourceLocation JOURNAL_ADVANCEMENT = new ResourceLocation(CarnisMod.MOD_ID, "read_research_journal");
    private static final ResourceLocation ARMOR_ADVANCEMENT = new ResourceLocation(CarnisMod.MOD_ID, "neuro_resonator_set");
    private static final ResourceLocation STAGE_1 = new ResourceLocation(CarnisMod.MOD_ID, "infection_stage_1");
    private static final ResourceLocation STAGE_2 = new ResourceLocation(CarnisMod.MOD_ID, "infection_stage_2");
    private static final ResourceLocation STAGE_3 = new ResourceLocation(CarnisMod.MOD_ID, "infection_stage_3");
    private static final ResourceLocation METAMORPHOSED = new ResourceLocation(CarnisMod.MOD_ID, "metamorphosed");
    private static final ResourceLocation NEXUS_BORN = new ResourceLocation(CarnisMod.MOD_ID, "nexus_born");
    private static final ResourceLocation BLOODFLOW_RITUAL = new ResourceLocation(CarnisMod.MOD_ID, "bloodflow_ritual");
    private static final ResourceLocation CAVE_EXPLORER = new ResourceLocation(CarnisMod.MOD_ID, "cave_explorer");

    private static final ResourceLocation ABANDONED_CAVES = new ResourceLocation(CarnisMod.MOD_ID, "abandoned_caves");
    private static final net.minecraft.tags.TagKey<net.minecraft.world.level.biome.Biome> ABANDONED_CAVES_TAG =
            net.minecraft.tags.TagKey.create(Registries.BIOME, ABANDONED_CAVES);

    /** id достижения → награда в биомассе. Порядок стабилен (LinkedHashMap). */
    private static final Map<String, Long> BIOMASS_REWARDS = new LinkedHashMap<>();
    static {
        BIOMASS_REWARDS.put("hive_first_block", 25L);
        BIOMASS_REWARDS.put("infection_stage_1", 25L);
        BIOMASS_REWARDS.put("infection_stage_2", 25L);
        BIOMASS_REWARDS.put("infection_stage_3", 50L);
        BIOMASS_REWARDS.put("metamorphosed", 100L);
        BIOMASS_REWARDS.put("serum_used", 25L);
        BIOMASS_REWARDS.put("antibiotics_used", 25L);
        BIOMASS_REWARDS.put("read_research_journal", 25L);
        BIOMASS_REWARDS.put("ossified_scythe", 25L);
        BIOMASS_REWARDS.put("amalgam_down", 50L);
        BIOMASS_REWARDS.put("sentinel_down", 50L);
        BIOMASS_REWARDS.put("cave_explorer", 50L);
        BIOMASS_REWARDS.put("neuro_resonator_set", 100L);
        BIOMASS_REWARDS.put("nexus_born", 100L);
        BIOMASS_REWARDS.put("bloodflow_ritual", 25L);
    }

    private static final String REWARD_FLAG_PREFIX = "carnis:bm_reward_";
    private static final int REWARD_CHECK_INTERVAL_TICKS = 20;
    private static final int NEXUS_WITNESS_RADIUS_SQR = 32 * 32;

    private ProgressionEvents() { }

    @SubscribeEvent
    public static void onReadJournal(PlayerInteractEvent.RightClickItem event) {
        if (!(event.getEntity() instanceof ServerPlayer player)
                || !event.getItemStack().is(ModItems.RESEARCH_JOURNAL.get())) return;
        award(player, JOURNAL_ADVANCEMENT, "read_research_journal");
    }

    @SubscribeEvent
    public static void onPlayerTick(TickEvent.PlayerTickEvent event) {
        if (event.phase != TickEvent.Phase.END || !(event.player instanceof ServerPlayer player)) return;
        if (wearingFullResonatorSet(player)) award(player, ARMOR_ADVANCEMENT, "neuro_resonator_set");
        if (player.tickCount % REWARD_CHECK_INTERVAL_TICKS != 0) return;
        awardInfectionStages(player);
        awardCaveExplorer(player);
        grantPendingBiomassRewards(player);
    }

    @SubscribeEvent(priority = EventPriority.LOWEST)
    public static void onTerminalDeath(LivingDeathEvent event) {
        if (event.isCanceled()) return;
        if (!(event.getEntity() instanceof ServerPlayer player)) return;
        if (!player.getPersistentData().getBoolean("carnis:terminal_attempt")) return;
        if (!event.getSource().is(ModDamageSources.ORGANIC_CONSUMPTION)) return;
        award(player, METAMORPHOSED, "metamorphosed");
    }

    private static void awardInfectionStages(ServerPlayer player) {
        int stage = PlayerInfectionManager.stage(PlayerInfectionManager.getPoints(player));
        if (stage >= 1) award(player, STAGE_1, "infection_stage_1");
        if (stage >= 2) award(player, STAGE_2, "infection_stage_2");
        if (stage >= 3) award(player, STAGE_3, "infection_stage_3");
    }

    private static void awardCaveExplorer(ServerPlayer player) {
        ServerLevel level = (ServerLevel) player.level();
        BlockPos pos = player.blockPosition();
        boolean inCave = level.getBiome(pos).is(ABANDONED_CAVES_TAG);
        if (inCave) award(player, CAVE_EXPLORER, "cave_explorer");
    }

    private static void grantPendingBiomassRewards(ServerPlayer player) {
        var server = player.getServer();
        if (server == null) return;
        for (Map.Entry<String, Long> entry : BIOMASS_REWARDS.entrySet()) {
            String flag = REWARD_FLAG_PREFIX + entry.getKey();
            if (player.getPersistentData().getBoolean(flag)) continue;
            var advancement = server.getAdvancements()
                    .getAdvancement(new ResourceLocation(CarnisMod.MOD_ID, entry.getKey()));
            if (advancement == null || !player.getAdvancements().getOrStartProgress(advancement).isDone()) continue;
            player.getPersistentData().putBoolean(flag, true);
            grantBiomass(player, entry.getValue());
        }
    }

    private static void grantBiomass(ServerPlayer player, long amount) {
        player.getCapability(PlayerBiomassCapability.PLAYER_BIOMASS).ifPresent(data -> {
            data.addBiomassPoints(amount);
            PlayerBiomassEvents.syncToPlayer(player);
            player.sendSystemMessage(Component.literal(
                    "§a[Carnis] +" + amount + " биомассы за достижение"));
        });
    }

    /** Сколько достижений дерева Карнис игрок уже выполнил. */
    public static int countCompletedAdvancements(ServerPlayer player) {
        var server = player.getServer();
        if (server == null) return 0;
        int done = 0;
        for (String key : BIOMASS_REWARDS.keySet()) {
            var advancement = server.getAdvancements()
                    .getAdvancement(new ResourceLocation(CarnisMod.MOD_ID, key));
            if (advancement != null
                    && player.getAdvancements().getOrStartProgress(advancement).isDone()) done++;
        }
        return done;
    }

    /** Всего достижений в дереве Карнис. */
    public static int totalAdvancementCount() {
        return BIOMASS_REWARDS.size();
    }

    /**
     * Выдать достижение «nexus_born» всем игрокам, стоящим рядом с местом
     * рождения Мозгового Нексуса (радиус 32 блока). Вызывается из
     * PulsingHeartBlockEntity после успешного спавна.
     */
    public static void awardNexusWitnessed(ServerLevel level, double x, double y, double z) {
        for (ServerPlayer witness : level.players()) {
            if (witness.distanceToSqr(x, y, z) > NEXUS_WITNESS_RADIUS_SQR) continue;
            award(witness, NEXUS_BORN, "nexus_born");
        }
    }

    private static boolean wearingFullResonatorSet(Player player) {
        return player.getItemBySlot(EquipmentSlot.HEAD).is(ModItems.NEURO_RESONATOR_HELMET.get())
                && player.getItemBySlot(EquipmentSlot.CHEST).is(ModItems.NEURO_RESONATOR_CHESTPLATE.get())
                && player.getItemBySlot(EquipmentSlot.LEGS).is(ModItems.NEURO_RESONATOR_LEGGINGS.get())
                && player.getItemBySlot(EquipmentSlot.FEET).is(ModItems.NEURO_RESONATOR_BOOTS.get());
    }

    /** Выдать достижение «Кровоток Улья» (по сигналу от Пульсирующего Сердца). */
    public static void awardBloodflowRitual(ServerPlayer player) {
        award(player, BLOODFLOW_RITUAL, "bloodflow_ritual");
    }

    private static void award(ServerPlayer player, ResourceLocation id, String criterion) {
        var server = player.getServer();
        if (server == null) return;
        var advancement = server.getAdvancements().getAdvancement(id);
        if (advancement != null) player.getAdvancements().award(advancement, criterion);
    }
}
