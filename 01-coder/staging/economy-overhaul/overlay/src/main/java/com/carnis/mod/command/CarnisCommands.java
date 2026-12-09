package com.carnis.mod.command;

import com.carnis.mod.CarnisMod;
import com.carnis.mod.capability.biomass.PlayerBiomassCapability;
import com.carnis.mod.capability.biomass.PlayerBiomassEvents;
import com.carnis.mod.capability.infection.PlayerInfectionApi;
import com.carnis.mod.network.ModMessages;
import com.carnis.mod.world.CarnisWorldData;
import com.carnis.mod.world.CarnisWorldData.AdaptationType;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.FloatArgumentType;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.LongArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.exceptions.DynamicCommandExceptionType;
import com.mojang.brigadier.suggestion.Suggestions;
import com.mojang.brigadier.suggestion.SuggestionsBuilder;
import net.minecraft.ChatFormatting;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.arguments.EntityArgument;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.ChunkPos;
import net.minecraftforge.event.RegisterCommandsEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

import java.util.Locale;
import java.util.concurrent.CompletableFuture;

@Mod.EventBusSubscriber(
        modid = CarnisMod.MOD_ID,
        bus = Mod.EventBusSubscriber.Bus.FORGE
)
public final class CarnisCommands {
    private static final int REQUIRED_PERMISSION_LEVEL = 2;
    private static final int DEFAULT_SHOCK_RADIUS_CHUNKS =
            CarnisWorldData.SYNAPSE_SHOCK_RADIUS_CHUNKS;
    private static final int MAX_SHOCK_RADIUS_CHUNKS = 16;

    private static final String VALID_ADAPTATION_TYPES =
            "FIRE, RANGED, MELEE, PILLARING, EXPLOSIVE, DARK";

    private static final DynamicCommandExceptionType
            INVALID_ADAPTATION_TYPE = new DynamicCommandExceptionType(
                    value -> Component.literal(
                            "Неизвестный тип адаптации '"
                                    + value
                                    + "'. Допустимые значения: "
                                    + VALID_ADAPTATION_TYPES
                    )
            );

    private CarnisCommands() {
    }

    @SubscribeEvent
    public static void onRegisterCommands(RegisterCommandsEvent event) {
        register(event.getDispatcher());
    }

    private static void register(
            CommandDispatcher<CommandSourceStack> dispatcher
    ) {
        dispatcher.register(
                Commands.literal("carnis")
                        .requires(
                                source -> source.hasPermission(
                                        REQUIRED_PERMISSION_LEVEL
                                )
                        )
                        .then(
                                Commands.literal("infection")
                                        .then(Commands.argument("targets", EntityArgument.players())
                                                .then(Commands.literal("get")
                                                        .executes(context -> infection(context, "get")))
                                                .then(Commands.literal("set")
                                                        .then(Commands.argument("value", FloatArgumentType.floatArg(0.0F, 100.0F))
                                                                .executes(context -> infection(context, "set"))))
                                                .then(Commands.literal("add")
                                                        .then(Commands.argument("value", FloatArgumentType.floatArg())
                                                                .executes(context -> infection(context, "add")))))
                        )
                        .then(
                                Commands.literal("info")
                                        .executes(CarnisCommands::showInfo)
                        )
                        .then(Commands.literal("locate")
                                .then(Commands.literal("heart").executes(CarnisCommands::locateNaturalHeart)))
                        .then(Commands.literal("economy")
                                .then(Commands.literal("heart")
                                        .then(Commands.argument("pos", BlockPosArgument.blockPos())
                                                .executes(CarnisCommands::inspectEconomyHeart)))
                                .then(Commands.literal("nexus")
                                        .then(Commands.argument("uuid", StringArgumentType.word())
                                                .executes(CarnisCommands::inspectEconomyNexus)))
                                .then(Commands.literal("spend")
                                        .then(Commands.argument("uuid", StringArgumentType.word())
                                                .executes(CarnisCommands::inspectEconomySpend)))
                                .then(Commands.literal("promotion")
                                        .then(Commands.argument("uuid", StringArgumentType.word())
                                                .executes(CarnisCommands::inspectEconomyPromotion)))
                                .then(Commands.literal("debug_bind_heart")
                                        .then(Commands.argument("pos", BlockPosArgument.blockPos())
                                                .executes(CarnisCommands::debugBindHeart)))
                                .then(Commands.literal("organ")
                                        .then(Commands.argument("pos", BlockPosArgument.blockPos())
                                                .executes(CarnisCommands::inspectEconomyOrgan)))
                                .then(Commands.literal("member")
                                        .then(Commands.argument("uuid", StringArgumentType.word())
                                                .executes(CarnisCommands::inspectEconomyMember))))
                        .then(
                                Commands.literal("add_points")
                                        .then(
                                                Commands.argument(
                                                                "amount",
                                                                LongArgumentType.longArg(1L, 1000000L)
                                                        )
                                                        .executes(
                                                                CarnisCommands::addPoints
                                                        )
                                        )
                        )
                        .then(
                                Commands.literal("set_points")
                                        .then(
                                                Commands.argument(
                                                                "amount",
                                                                LongArgumentType.longArg(0L, 1000000L)
                                                        )
                                                        .executes(CarnisCommands::setPoints)
                                        )
                        )
                        .then(
                                Commands.literal("set_adaptation")
                                        .then(
                                                Commands.argument(
                                                                "type",
                                                                StringArgumentType.word()
                                                        )
                                                        .suggests(
                                                                CarnisCommands::suggestAdaptationTypes
                                                        )
                                                        .then(
                                                                Commands.argument(
                                                                                "level",
                                                                                LongArgumentType.longArg(
                                                                                        0L
                                                                                )
                                                                        )
                                                                        .executes(
                                                                                CarnisCommands::setAdaptation
                                                                        )
                                                        )
                                        )
                        )
                        .then(
                                Commands.literal("shock_chunk")
                                        .executes(
                                                context -> shockChunk(
                                                        context,
                                                        DEFAULT_SHOCK_RADIUS_CHUNKS
                                                )
                                        )
                                        .then(
                                                Commands.argument(
                                                                "radius",
                                                                IntegerArgumentType.integer(
                                                                        0,
                                                                        MAX_SHOCK_RADIUS_CHUNKS
                                                                )
                                                        )
                                                        .executes(
                                                                context -> shockChunk(
                                                                        context,
                                                                        IntegerArgumentType.getInteger(
                                                                                context,
                                                                                "radius"
                                                                        )
                                                                )
                                                        )
                                        )
                        )
        );
    }

    private static com.carnis.mod.economy.HiveEconomyData diagnosticEconomy(CommandSourceStack source) {
        try {
            return com.carnis.mod.economy.HiveEconomyStore.attachExisting(source.getLevel());
        } catch (java.io.IOException | IllegalStateException unavailable) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=inspect_unavailable dimension={} reason={}", source.getLevel().dimension(), unavailable.toString());
            source.sendFailure(Component.literal("[Carnis] Снимок экономики недоступен или повреждён; данные не создавались."));
            return null;
        }
    }

    private static int locateNaturalHeart(CommandContext<CommandSourceStack> context) {
        var source = context.getSource();
        var data = diagnosticEconomy(source);
        if (data == null) return 0;
        var found = com.carnis.mod.economy.NaturalHeartLocator.nearest(source.getLevel(),
                BlockPos.containing(source.getPosition()), data);
        if (found == null) {
            source.sendFailure(Component.literal("[Carnis] Зарегистрированное сердце заражённого не найдено. Старые сердца без отметки происхождения не учитываются."));
            return 0;
        }
        var p = found.position();
        String state = found.loaded() ? "подтверждено в загруженном чанке" : "последняя известная позиция, чанк не загружен";
        source.sendSuccess(() -> Component.literal("[Carnis] Сердце заражённого: " + p.getX() + " " + p.getY() + " " + p.getZ() + " (" + state + ")"), false);
        return 1;
    }

    private static int inspectEconomyOrgan(CommandContext<CommandSourceStack> context) {
        var source = context.getSource();
        var pos = BlockPosArgument.getBlockPos(context, "pos");
        var data = diagnosticEconomy(source);
        if (data == null) return 0;
        var binding = data.block(pos.asLong());
        boolean loaded = source.getLevel().isInWorldBounds(pos) && source.getLevel().hasChunkAt(pos);
        if (binding == null || (binding.kind() != com.carnis.mod.economy.HiveOwnership.BlockKind.FLUID_BASIN
                && binding.kind() != com.carnis.mod.economy.HiveOwnership.BlockKind.DIGESTIVE_ORGAN
                && binding.kind() != com.carnis.mod.economy.HiveOwnership.BlockKind.EYE
                && binding.kind() != com.carnis.mod.economy.HiveOwnership.BlockKind.PILLAR
                && binding.kind() != com.carnis.mod.economy.HiveOwnership.BlockKind.DOME
                && binding.kind() != com.carnis.mod.economy.HiveOwnership.BlockKind.SPIRE
                && binding.kind() != com.carnis.mod.economy.HiveOwnership.BlockKind.WHIP
                && binding.kind() != com.carnis.mod.economy.HiveOwnership.BlockKind.BLOOMER
                && binding.kind() != com.carnis.mod.economy.HiveOwnership.BlockKind.SYNAPTIC_PYLON
                && binding.kind() != com.carnis.mod.economy.HiveOwnership.BlockKind.RIB)) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=inspect_organ pos={} loaded={} status=not_indexed", pos, loaded);
            source.sendFailure(Component.literal("[Carnis] Орган не зарегистрирован в индексе экономики."));
            return 0;
        }
        var hive = binding.hive();
        var checked = binding.kind() == com.carnis.mod.economy.HiveOwnership.BlockKind.EYE
                ? com.carnis.mod.economy.EyeEconomy.binding(source.getLevel(), pos)
                : binding.kind() == com.carnis.mod.economy.HiveOwnership.BlockKind.PILLAR
                    ? com.carnis.mod.economy.PillarEconomy.binding(source.getLevel(), pos)
                    : binding.kind() == com.carnis.mod.economy.HiveOwnership.BlockKind.DOME
                        ? com.carnis.mod.economy.DomeEconomy.binding(source.getLevel(), pos)
                        : binding.kind() == com.carnis.mod.economy.HiveOwnership.BlockKind.SPIRE
                            ? com.carnis.mod.economy.SpireEconomy.binding(source.getLevel(), pos)
                            : binding.kind() == com.carnis.mod.economy.HiveOwnership.BlockKind.WHIP
                                ? com.carnis.mod.economy.WhipEconomy.binding(source.getLevel(), pos)
                                : binding.kind() == com.carnis.mod.economy.HiveOwnership.BlockKind.BLOOMER
                                    ? com.carnis.mod.economy.BloomerEconomy.binding(source.getLevel(), pos)
                                    : binding.kind() == com.carnis.mod.economy.HiveOwnership.BlockKind.SYNAPTIC_PYLON
                                        ? com.carnis.mod.economy.SynapticPylonEconomy.binding(source.getLevel(), pos)
                                        : binding.kind() == com.carnis.mod.economy.HiveOwnership.BlockKind.RIB
                                            ? com.carnis.mod.economy.RibEconomy.binding(source.getLevel(), pos)
                                            : com.carnis.mod.economy.BasinEconomy.binding(source.getLevel(), pos);
        var assembly = com.carnis.mod.economy.BasinEconomy.assembly(source.getLevel(), pos);
        String message = "[Carnis] Запись органа " + pos + "; тип=" + binding.kind() + "; проверка=" + (checked != null ? "MATCH" : "UNAVAILABLE_OR_CONFLICT") + "; загружен=" + loaded + "; улей=" + hive
                + "; экземпляр=" + binding.instance() + "; доступно=" + data.available(hive)
                + "; удержано=" + data.held(hive) + "; резерв=" + data.reserve(hive)
                + (assembly == null ? "" : "; сборка: исправна=" + assembly.valid() + ", жертв=" + assembly.prey() + ", видов=" + assembly.sacrificeTypes())
                + ". Проверка показывает только загруженное состояние.";
        CarnisMod.LOGGER.info("[CarnisEconomy] event=inspect_organ pos={} loaded={} kind={} verified={} hive={} instance={} available={} held={} reserve={} assembly={}",
                pos, loaded, binding.kind(), checked != null, hive, binding.instance(), data.available(hive), data.held(hive), data.reserve(hive), assembly);
        source.sendSuccess(() -> Component.literal(message), false);
        return 1;
    }

    private static int inspectEconomyMember(CommandContext<CommandSourceStack> context) {
        var source = context.getSource();
        String raw = StringArgumentType.getString(context, "uuid");
        java.util.UUID id;
        try {
            id = java.util.UUID.fromString(raw);
            if (!id.toString().equalsIgnoreCase(raw)) throw new IllegalArgumentException("noncanonical UUID");
        } catch (IllegalArgumentException invalid) {
            source.sendFailure(Component.literal("[Carnis] Нужен полный UUID существа."));
            return 0;
        }
        var data = diagnosticEconomy(source);
        if (data == null) return 0;
        var entry = data.entity(id);
        var entity = source.getLevel().getEntity(id);
        java.util.UUID verified = entity instanceof net.minecraft.world.entity.LivingEntity living
                ? com.carnis.mod.economy.HiveFocusGame.memberHive(source.getLevel(), living) : null;
        String status = entity == null ? "unloaded_or_absent" : verified != null ? "match" : "unbound_or_conflict";
        String message = "[Carnis] Существо=" + id + "; состояние=" + status
                + "; запись=" + (entry == null ? "нет" : entry.hive() + "/" + entry.kind())
                + (verified == null ? "" : "; доступно=" + data.available(verified) + "; резерв=" + data.reserve(verified));
        CarnisMod.LOGGER.info("[CarnisEconomy] event=inspect_member member={} status={} indexed_hive={} verified_hive={}",
                id, status, entry == null ? null : entry.hive(), verified);
        source.sendSuccess(() -> Component.literal(message), false);
        return verified == null ? 0 : 1;
    }

    private static int debugBindHeart(CommandContext<CommandSourceStack> context) {
        var source = context.getSource();
        var pos = BlockPosArgument.getBlockPos(context, "pos");
        try {
            String result = com.carnis.mod.economy.HiveHeartExperiment.activate(source.getLevel(), pos);
            source.sendSuccess(() -> Component.literal("[Carnis] " + result), false);
            return result.startsWith("OK ") ? 1 : 0;
        } catch (java.io.IOException | IllegalStateException failure) {
            CarnisMod.LOGGER.info("[CarnisEconomy] event=debug_bind_failed pos={} reason={}", pos, failure.toString());
            source.sendFailure(Component.literal("[Carnis] Ошибка привязки; см. latest.log: " + failure));
            return 0;
        }
    }

    private static int inspectEconomySpend(CommandContext<CommandSourceStack> context) {
        var source = context.getSource();
        String raw = StringArgumentType.getString(context, "uuid");
        java.util.UUID tx;
        try {
            tx = java.util.UUID.fromString(raw);
            if (!tx.toString().equalsIgnoreCase(raw)) throw new IllegalArgumentException("noncanonical UUID");
        } catch (IllegalArgumentException invalid) {
            source.sendFailure(Component.literal("[Carnis] Нужен полный UUID операции.")); return 0;
        }
        var data = diagnosticEconomy(source);
        if (data == null) return 0;
        var entry = data.spend(tx);
        if (entry == null) { source.sendFailure(Component.literal("[Carnis] Операция не найдена.")); return 0; }
        var plan = entry.plan();
        CarnisMod.LOGGER.info("[CarnisEconomy] event=inspect_spend tx={} hive={} action={} cost={} state={} target={} instance={} source={} source_instance={}",
                tx, plan.hive(), plan.action(), plan.cost(), entry.state(),
                plan.targetPosition() == null ? null : net.minecraft.core.BlockPos.of(plan.targetPosition()), plan.targetInstance(),
                plan.sourcePosition() == null ? null : net.minecraft.core.BlockPos.of(plan.sourcePosition()), plan.sourceInstance());
        String children = plan.action() == com.carnis.mod.economy.HiveSpendJournal.Action.BULB_BIRTH
                ? "; дети=" + com.carnis.mod.economy.BulbBirthEconomy.childId(tx, 0)
                    + (plan.cost() == 50 ? ", " + com.carnis.mod.economy.BulbBirthEconomy.childId(tx, 1) : "") : "";
        if (!children.isEmpty()) CarnisMod.LOGGER.info("[CarnisEconomy] event=inspect_spend_children tx={}{}", tx, children);
        source.sendSuccess(() -> Component.literal("[Carnis] Операция " + tx + "; улей=" + plan.hive()
                + "; действие=" + plan.action() + "; сумма=" + plan.cost() + "; состояние=" + entry.state()
                + "; цель=" + (plan.targetPosition() == null ? "не записана" : net.minecraft.core.BlockPos.of(plan.targetPosition()))
                + "; экземпляр=" + plan.targetInstance()
                + (plan.sourcePosition() == null ? "" : "; источник=" + net.minecraft.core.BlockPos.of(plan.sourcePosition())
                    + "; экземпляр источника=" + plan.sourceInstance()) + children + ". См. latest.log."), false);
        return 1;
    }

    private static int inspectEconomyPromotion(CommandContext<CommandSourceStack> context) {
        var source = context.getSource();
        String raw = StringArgumentType.getString(context, "uuid");
        java.util.UUID tx;
        try {
            tx = java.util.UUID.fromString(raw);
            if (!tx.toString().equalsIgnoreCase(raw)) throw new IllegalArgumentException("noncanonical UUID");
        } catch (IllegalArgumentException invalid) {
            source.sendFailure(Component.literal("[Carnis] Нужен полный UUID операции."));
            return 0;
        }
        var data = diagnosticEconomy(source);
        if (data == null) return 0;
        var entry = data.promotion(tx);
        if (entry == null) {
            source.sendFailure(Component.literal("[Carnis] Операция не найдена."));
            return 0;
        }
        var plan = entry.plan();
        var observed = com.carnis.mod.economy.HivePromotionObserver.observe(source.getLevel(), plan);
        CarnisMod.LOGGER.info("[CarnisEconomy] event=inspect_promotion tx={} hive={} state={} parent={} first={} second={} nexus={} live_pattern={} observed={} available={} held={} reserve={} durable_world_proof=false",
                tx, plan.hive(), entry.state(), net.minecraft.core.BlockPos.of(plan.parentPosition()),
                net.minecraft.core.BlockPos.of(plan.firstPosition()), net.minecraft.core.BlockPos.of(plan.secondPosition()),
                plan.nexus(), observed.livePattern(), observed, data.available(plan.hive()), data.held(plan.hive()), data.reserve(plan.hive()));
        source.sendSuccess(() -> Component.literal("[Carnis] Операция " + tx + "; улей=" + plan.hive()
                + "; состояние=" + entry.state() + "; живое состояние=" + observed.livePattern()
                + "; удержано=" + data.held(plan.hive()) + ". Это не доказательство сохранения мира; см. latest.log."), false);
        return 1;
    }

    private static int inspectEconomyHeart(CommandContext<CommandSourceStack> context) {
        var data = diagnosticEconomy(context.getSource());
        if (data == null) return 0;
        var pos = BlockPosArgument.getBlockPos(context, "pos");
        return showEconomyDiagnostic(context.getSource(),
                com.carnis.mod.economy.HiveGameDiagnostics.heart(context.getSource().getLevel(), pos, data));
    }

    private static int inspectEconomyNexus(CommandContext<CommandSourceStack> context) {
        String raw = StringArgumentType.getString(context, "uuid");
        java.util.UUID id;
        try {
            id = java.util.UUID.fromString(raw);
            if (!id.toString().equalsIgnoreCase(raw)) throw new IllegalArgumentException("noncanonical UUID");
        } catch (IllegalArgumentException invalid) {
            context.getSource().sendFailure(Component.literal("[Carnis] Нужен полный UUID Нексуса."));
            return 0;
        }
        var data = diagnosticEconomy(context.getSource());
        if (data == null) return 0;
        return showEconomyDiagnostic(context.getSource(),
                com.carnis.mod.economy.HiveGameDiagnostics.nexus(context.getSource().getLevel(), id, data));
    }

    private static int showEconomyDiagnostic(CommandSourceStack source,
            com.carnis.mod.economy.HiveGameDiagnostics.Snapshot snapshot) {
        CarnisMod.LOGGER.info("[CarnisEconomy] event=inspect dimension={} status={} hive={} instance={} available={} held={} reserve={}",
                source.getLevel().dimension(), snapshot.status(), snapshot.hive(), snapshot.instance(),
                snapshot.available(), snapshot.held(), snapshot.reserve());
        source.sendSuccess(() -> Component.literal("[Carnis] Индекс экономики: " + snapshot.status()
                + " (MATCH — только проверка загруженного объекта, не гарантия сохранения)"), false);
        if (snapshot.hive() != null) source.sendSuccess(() -> Component.literal("Улей: " + snapshot.hive()
                + "; экземпляр: " + snapshot.instance() + "; доступно: " + snapshot.available()
                + "; удержано: " + snapshot.held() + "; резерв: " + snapshot.reserve()), false);
        return snapshot.status() == com.carnis.mod.economy.HiveGameDiagnostics.Status.MATCH ? 1 : 0;
    }

    private static int infection(CommandContext<CommandSourceStack> context, String action)
            throws CommandSyntaxException {
        var players = EntityArgument.getPlayers(context, "targets");
        float amount = action.equals("get") ? 0.0F : FloatArgumentType.getFloat(context, "value");
        for (ServerPlayer player : players) {
            if (action.equals("set")) {
                PlayerInfectionApi.setInfectionLevel(player, amount);
            } else if (action.equals("add")) {
                PlayerInfectionApi.addInfection(player, amount);
            }
            float current = PlayerInfectionApi.getInfectionLevel(player);
            context.getSource().sendSuccess(
                    () -> Component.literal(player.getGameProfile().getName() + ": " + current + "%"),
                    !action.equals("get")
            );
        }
        return players.size();
    }

    private static int showInfo(
            CommandContext<CommandSourceStack> context
    ) {
        CommandSourceStack source = context.getSource();
        ServerLevel serverLevel = source.getLevel();
        CarnisWorldData worldData = CarnisWorldData.get(serverLevel);
        ChunkPos chunkPos = getSourceChunk(source);
        long currentGameTime = serverLevel.getGameTime();
        Long expiresAt = worldData.getShockedChunks().get(chunkPos);
        long remainingShockTicks = expiresAt == null
                || expiresAt <= currentGameTime
                ? 0L
                : expiresAt - currentGameTime;
        long remainingShockSeconds = remainingShockTicks / 20L;

        if (remainingShockTicks % 20L != 0L) {
            remainingShockSeconds++;
        }

        source.sendSuccess(
                () -> Component.literal(
                                "=== Carnis: Adaptive Hivemind ==="
                        )
                        .withStyle(ChatFormatting.DARK_RED),
                false
        );
        source.sendSuccess(
                () -> Component.literal(
                        "Измерение: "
                                + serverLevel.dimension().location()
                ),
                false
        );
        source.sendSuccess(
                () -> Component.literal(
                                "Старый фонд измерения (не казна улья): "
                                        + worldData.getBiomassPoints()
                        )
                        .withStyle(ChatFormatting.GOLD),
                false
        );

        if (remainingShockTicks > 0L) {
            long displayedSeconds = remainingShockSeconds;
            source.sendSuccess(
                    () -> Component.literal(
                                    "Чанк ["
                                            + chunkPos.x
                                            + ", "
                                            + chunkPos.z
                                            + "]: ШОК АКТИВЕН, осталось "
                                            + displayedSeconds
                                            + " с ("
                                            + remainingShockTicks
                                            + " тиков)"
                            )
                            .withStyle(ChatFormatting.AQUA),
                    false
            );
        } else {
            source.sendSuccess(
                    () -> Component.literal(
                                    "Чанк ["
                                            + chunkPos.x
                                            + ", "
                                            + chunkPos.z
                                            + "]: шок неактивен"
                            )
                            .withStyle(ChatFormatting.GRAY),
                    false
            );
        }

        source.sendSuccess(
                () -> Component.literal("Матрица адаптации:")
                        .withStyle(ChatFormatting.DARK_AQUA),
                false
        );

        for (AdaptationType type : AdaptationType.values()) {
            long adaptationLevel = worldData.getAdaptation(type);
            source.sendSuccess(
                    () -> Component.literal(
                            "  " + type.name() + ": " + adaptationLevel
                    ),
                    false
            );
        }

        ServerPlayer self = source.getPlayer();
        if (self != null) {
            float infection = com.carnis.mod.infection.PlayerInfectionManager.getPoints(self);
            int stage = com.carnis.mod.infection.PlayerInfectionManager.stage(infection);
            long biomass = self.getCapability(com.carnis.mod.capability.biomass.PlayerBiomassCapability.PLAYER_BIOMASS)
                    .map(com.carnis.mod.capability.biomass.PlayerBiomassData::getBiomassPoints)
                    .orElse(0L);
            int done = com.carnis.mod.event.ProgressionEvents.countCompletedAdvancements(self);
            int total = com.carnis.mod.event.ProgressionEvents.totalAdvancementCount();
            source.sendSuccess(
                    () -> Component.literal(
                            "Инфекция: " + (int) Math.floor(infection) + "% (стадия " + stage + "/4)")
                            .withStyle(ChatFormatting.GOLD),
                    false
            );
            source.sendSuccess(
                    () -> Component.literal("Личная биомасса: " + biomass)
                            .withStyle(ChatFormatting.GOLD),
                    false
            );
            source.sendSuccess(
                    () -> Component.literal("Достижения Карнис: " + done + "/" + total)
                            .withStyle(ChatFormatting.GOLD),
                    false
            );
        }

        return 1;
    }

    private static int addPoints(
            CommandContext<CommandSourceStack> context
    ) throws CommandSyntaxException {
        ServerPlayer player = context.getSource().getPlayerOrException();
        long amount = LongArgumentType.getLong(context, "amount");
        var biomass = player.getCapability(PlayerBiomassCapability.PLAYER_BIOMASS);
        if (!biomass.isPresent()) {
            player.sendSystemMessage(Component.literal(
                    "§c[Carnis] Ошибка: данные биомассы не найдены"));
            return 0;
        }
        biomass.ifPresent(data -> {
            data.addBiomassPoints(amount);
            PlayerBiomassEvents.syncToPlayer(player);
            player.sendSystemMessage(Component.literal(
                    "§a[Carnis] Добавлено " + amount + " биомассы. Итого: "
                            + data.getBiomassPoints()));
        });
        return 1;
    }

    private static int setPoints(
            CommandContext<CommandSourceStack> context
    ) throws CommandSyntaxException {
        ServerPlayer player = context.getSource().getPlayerOrException();
        long amount = LongArgumentType.getLong(context, "amount");
        var biomass = player.getCapability(PlayerBiomassCapability.PLAYER_BIOMASS);
        if (!biomass.isPresent()) {
            player.sendSystemMessage(Component.literal(
                    "§c[Carnis] Ошибка: данные биомассы не найдены"));
            return 0;
        }
        biomass.ifPresent(data -> {
            data.setBiomassPoints(amount);
            PlayerBiomassEvents.syncToPlayer(player);
            player.sendSystemMessage(Component.literal(
                    "§a[Carnis] Биомасса установлена: " + amount));
        });
        return amount > 0L ? 1 : 0;
    }

    private static int setAdaptation(
            CommandContext<CommandSourceStack> context
    ) throws CommandSyntaxException {
        CommandSourceStack source = context.getSource();
        ServerLevel serverLevel = source.getLevel();
        String rawType = StringArgumentType.getString(context, "type");
        AdaptationType type = parseAdaptationType(rawType);
        long requestedLevel = LongArgumentType.getLong(context, "level");
        CarnisWorldData worldData = CarnisWorldData.get(serverLevel);
        long previousLevel = worldData.getAdaptation(type);
        long updatedLevel = worldData.setAdaptation(type, requestedLevel);
        boolean changed = updatedLevel != previousLevel;

        if (changed) {
            ModMessages.sendToPlayersInLevel(serverLevel);
        }

        ChatFormatting color = changed
                ? ChatFormatting.GREEN
                : ChatFormatting.YELLOW;
        source.sendSuccess(
                () -> Component.literal(
                                "Адаптация "
                                        + type.name()
                                        + ": "
                                        + previousLevel
                                        + " -> "
                                        + updatedLevel
                        )
                        .withStyle(color),
                changed
        );

        return 1;
    }

    private static int shockChunk(
            CommandContext<CommandSourceStack> context,
            int radiusChunks
    ) {
        CommandSourceStack source = context.getSource();
        ServerLevel serverLevel = source.getLevel();
        ChunkPos centerChunk = getSourceChunk(source);
        CarnisWorldData worldData = CarnisWorldData.get(serverLevel);
        int changedChunks = worldData.shockChunkArea(
                centerChunk,
                radiusChunks,
                serverLevel.getGameTime()
        );
        boolean changed = changedChunks > 0;

        if (changed) {
            ModMessages.sendToPlayersInLevel(serverLevel);
        }

        int diameterChunks = radiusChunks * 2 + 1;
        long durationSeconds =
                CarnisWorldData.SYNAPSE_SHOCK_DURATION_TICKS / 20L;
        ChatFormatting color = changed
                ? ChatFormatting.AQUA
                : ChatFormatting.YELLOW;

        source.sendSuccess(
                () -> Component.literal(
                                "Шок чанков: центр ["
                                        + centerChunk.x
                                        + ", "
                                        + centerChunk.z
                                        + "], радиус "
                                        + radiusChunks
                                        + ", область "
                                        + diameterChunks
                                        + "x"
                                        + diameterChunks
                                        + ", длительность "
                                        + durationSeconds
                                        + " с, обновлено чанков: "
                                        + changedChunks
                        )
                        .withStyle(color),
                changed
        );

        return 1;
    }

    private static AdaptationType parseAdaptationType(String rawType)
            throws CommandSyntaxException {
        try {
            return AdaptationType.valueOf(
                    rawType.toUpperCase(Locale.ROOT)
            );
        } catch (IllegalArgumentException exception) {
            throw INVALID_ADAPTATION_TYPE.create(rawType);
        }
    }

    private static CompletableFuture<Suggestions> suggestAdaptationTypes(
            CommandContext<CommandSourceStack> context,
            SuggestionsBuilder builder
    ) {
        String remaining = builder.getRemaining().toUpperCase(Locale.ROOT);

        for (AdaptationType type : AdaptationType.values()) {
            if (type.name().startsWith(remaining)) {
                builder.suggest(type.name());
            }
        }

        return builder.buildFuture();
    }

    private static ChunkPos getSourceChunk(CommandSourceStack source) {
        return new ChunkPos(BlockPos.containing(source.getPosition()));
    }
}
