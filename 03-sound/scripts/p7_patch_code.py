#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Правки кода Пакета 7 «Дальнее»: 6 файлов Java, 1 новый файл Java и 2 файла lang.

    python3 p7_patch_code.py <эталон> <каталог патча>

Эталон — распакованный Пакет 6 (каталог с `src/...`); в каталог патча записываются только
изменённые и новые файлы в раскладке пакета. Эталон не меняется.

Что делает (CARNIS_Sound_Plan.md §8):
  * `client/sound/HiveAmbientSoundHandler.java` — слой охоты: не позиционная петля
    `hive.hunt_pulse`, громкость по расстоянию до ближайшего охотника, гаснет без пульса;
  * `entity/ai/HiveSwarmCoordinator.java` — сервер отмечает мобов роя, у которых цель — игрок,
    и шлёт пульс не чаще раза в 10 тиков;
  * `network/ModMessages.java` + новый `network/packet/ClientboundHuntPulsePacket.java` — пакет
    пульса, версия протокола 3 → 4;
  * `sound/CarnisSoundTypes.java`, `init/ModBlocks.java` — четыре типа ткани (мягкая, плотная,
    мокрая, хруст) вместо одного `organic()` у 37 блоков плоти;
  * `init/ModSounds.java` — 13 новых событий, 77 удалённых (резерв и `hive.block_place`);
  * `lang/en_us.json`, `lang/ru_ru.json` — 18 ключей субтитров (5 Пакета 6 + 13 новых),
    77 ключей удалённых событий убраны.

Каждая замена требует ровно одного вхождения в файле, иначе скрипт падает: повторный
запуск на уже пропатченном каталоге и несовпадение версии исходника не проходят молча.
"""
import json
import os
import re
import sys

HUB = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(HUB, "transfer", "4110_p7", "scripts"))
import p7_plan as P  # noqa: E402

JAVA = "src/main/java/com/carnis/mod/"

# ── Новый файл ────────────────────────────────────────────────────────────────
HUNT_PACKET = '''package com.carnis.mod.network.packet;

import com.carnis.mod.client.sound.HiveAmbientSoundHandler;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.network.NetworkDirection;
import net.minecraftforge.network.NetworkEvent;

import java.util.function.Supplier;

/**
 * Пакет 7 «Дальнее»: пульс погони. Пока рой преследует игрока, сервер шлёт пакет не чаще
 * раза в полсекунды; {@code nearest} — расстояние до ближайшего охотника в блоках (громкость
 * слоя охоты). Клиент гасит слой сам, если пакетов нет дольше двух секунд.
 */
public record ClientboundHuntPulsePacket(float nearest) {
    private static final float MAX_NEAREST = 64.0F;

    public ClientboundHuntPulsePacket {
        if (!Float.isFinite(nearest)) {
            nearest = MAX_NEAREST;
        } else {
            nearest = Math.max(0.0F, Math.min(MAX_NEAREST, nearest));
        }
    }

    public static void encode(ClientboundHuntPulsePacket packet, FriendlyByteBuf buffer) {
        buffer.writeFloat(packet.nearest());
    }

    public static ClientboundHuntPulsePacket decode(FriendlyByteBuf buffer) {
        return new ClientboundHuntPulsePacket(buffer.readFloat());
    }

    public static void handle(
            ClientboundHuntPulsePacket packet,
            Supplier<NetworkEvent.Context> contextSupplier
    ) {
        NetworkEvent.Context context = contextSupplier.get();

        if (context.getDirection() != NetworkDirection.PLAY_TO_CLIENT) {
            context.setPacketHandled(true);
            return;
        }

        DistExecutor.unsafeRunWhenOn(
                Dist.CLIENT,
                () -> () -> HiveAmbientSoundHandler.onHuntPulse(packet.nearest())
        );

        context.setPacketHandled(true);
    }
}
'''

# ── Тексты замен ──────────────────────────────────────────────────────────────
HUNT_CONSTANTS = (
    '    private static final int STINGER_DEEP = 2;\n'
    '    private static final long NO_SCHEDULED_TIME = -1L;\n'
)
HUNT_CONSTANTS_NEW = HUNT_CONSTANTS + (
    '    // Пакет 7 «Дальнее»: слой охоты — включается пульсом сервера (ClientboundHuntPulsePacket)\n'
    '    private static final int HUNT_SIGNAL_TICKS = 40;\n'
    '    private static final float HUNT_VOLUME = 0.85F;\n'
    '    private static final double HUNT_NEAR_DISTANCE = 8.0D;\n'
    '    private static final double HUNT_FAR_DISTANCE = 28.0D;\n'
    '    private static final float HUNT_FAR_FACTOR = 0.5F;\n'
)

HUNT_FIELDS = '    private static boolean zoneKnown = false;\n'
HUNT_FIELDS_NEW = HUNT_FIELDS + (
    '    private static int huntSignalTicks;\n'
    '    private static float huntNearest = (float) HUNT_FAR_DISTANCE;\n'
    '    private static HiveAmbientSoundInstance huntSound;\n'
)

HUNT_TICK = (
    '        playerWasPresent = true;\n'
    '        if (level != lastLevel) {\n'
    '            reset();\n'
    '            lastLevel = level;\n'
    '        }\n'
)
HUNT_TICK_NEW = HUNT_TICK + '        updateHunt(client, level);\n'

HUNT_METHODS = (
    '    /** Пакет 7: пульс погони от сервера — рой преследует игрока; nearest — блоков до ближайшего охотника. */\n'
    '    public static void onHuntPulse(float nearest) {\n'
    '        ClientLevel level = Minecraft.getInstance().level;\n'
    '        if (level == null || level != lastLevel) return;\n'
    '        huntSignalTicks = HUNT_SIGNAL_TICKS;\n'
    '        huntNearest = Mth.clamp(nearest, 0.0F, (float) HUNT_FAR_DISTANCE);\n'
    '    }\n'
    '\n'
    '    /** Пакет 7: слой охоты. Громкость — по расстоянию до ближайшего охотника, гаснет без пульса. */\n'
    '    private static void updateHunt(Minecraft client, ClientLevel level) {\n'
    '        if (huntSound != null && huntSound.isStopped()) huntSound = null;\n'
    '        boolean hunted = huntSignalTicks > 0;\n'
    '        if (hunted) huntSignalTicks--;\n'
    '        if (hunted && !hasAmbientAssets("hive/hunt_pulse_01", "hive/hunt_pulse_02")) hunted = false;\n'
    '        if (!hunted) {\n'
    '            if (huntSound != null) huntSound.setTarget(0.0F);\n'
    '            return;\n'
    '        }\n'
    '        float proximity = Mth.clamp(\n'
    '                (float) ((HUNT_FAR_DISTANCE - huntNearest) / (HUNT_FAR_DISTANCE - HUNT_NEAR_DISTANCE)), 0.0F, 1.0F);\n'
    '        float target = HUNT_VOLUME * Mth.lerp(proximity, HUNT_FAR_FACTOR, 1.0F);\n'
    '        if (huntSound == null) {\n'
    '            huntSound = new HiveAmbientSoundInstance(level, ModSounds.HUNT_PULSE.get(), target);\n'
    '            client.getSoundManager().play(huntSound);\n'
    '        } else {\n'
    '            huntSound.setTarget(target);\n'
    '        }\n'
    '    }\n'
    '\n'
)

HUNT_RESET = (
    '        heartbeatPlaying = false;\n'
    '        zoneKnown = false;\n'
    '    }\n'
)
HUNT_RESET_NEW = (
    '        heartbeatPlaying = false;\n'
    '        zoneKnown = false;\n'
    '        if (huntSound != null) huntSound.end();\n'
    '        huntSound = null;\n'
    '        huntSignalTicks = 0;\n'
    '        huntNearest = (float) HUNT_FAR_DISTANCE;\n'
    '    }\n'
)

COORD_IMPORTS = (
    'import com.carnis.mod.init.ModSounds;\n'
    'import net.minecraft.core.BlockPos;\n'
    'import net.minecraft.nbt.CompoundTag;\n'
    'import net.minecraft.server.level.ServerLevel;\n'
)
COORD_IMPORTS_NEW = (
    'import com.carnis.mod.init.ModSounds;\n'
    'import com.carnis.mod.network.ModMessages;\n'
    'import net.minecraft.core.BlockPos;\n'
    'import net.minecraft.nbt.CompoundTag;\n'
    'import net.minecraft.server.level.ServerLevel;\n'
    'import net.minecraft.server.level.ServerPlayer;\n'
)

COORD_CONSTANTS = '    private static final String FRENZY_DIM = "carnis:frenzy_dim";\n'
COORD_CONSTANTS_NEW = COORD_CONSTANTS + (
    '    // Пакет 7 «Дальнее»: пульс погони для клиентского слоя охоты (пока у моба роя цель — игрок)\n'
    '    private static final String HUNT_DIM = "carnis:hunt_dim";\n'
    '    private static final String HUNT_UNTIL = "carnis:hunt_until";\n'
    '    private static final String HUNT_NEAREST = "carnis:hunt_nearest";\n'
    '    private static final String HUNT_SENT_AT = "carnis:hunt_sent_at";\n'
    '    private static final double HUNT_RADIUS = 32.0D;\n'
    '    private static final long HUNT_HOLD_TICKS = 40L;\n'
    '    private static final long HUNT_REFRESH_TICKS = 10L;\n'
)

COORD_TICK = (
    '        if (mob.getTarget() != null && !validTarget(mob, mob.getTarget())) mob.setTarget(null);\n'
    '    }\n'
    '    private static void issueDefense(Mob mob, ServerLevel level, BlockPos pos) {\n'
)
COORD_TICK_NEW = (
    '        if (mob.getTarget() != null && !validTarget(mob, mob.getTarget())) mob.setTarget(null);\n'
    '        if (mob.getTarget() instanceof ServerPlayer hunted) sendHuntPulse(hunted, mob, level);\n'
    '    }\n'
    '    /** Пакет 7: отметить, что рой преследует игрока; пакет клиенту — не чаще раза в 10 тиков. */\n'
    '    private static void sendHuntPulse(ServerPlayer player, Mob hunter, ServerLevel level) {\n'
    '        double distance = hunter.distanceTo(player);\n'
    '        if (distance > HUNT_RADIUS) return;\n'
    '        CompoundTag tag = player.getPersistentData();\n'
    '        long now = level.getGameTime();\n'
    '        String dim = dimension(level);\n'
    '        boolean sameWindow = dim.equals(tag.getString(HUNT_DIM)) && tag.getLong(HUNT_UNTIL) > now;\n'
    '        if (!sameWindow || distance < tag.getFloat(HUNT_NEAREST)) tag.putFloat(HUNT_NEAREST, (float) distance);\n'
    '        tag.putString(HUNT_DIM, dim);\n'
    '        tag.putLong(HUNT_UNTIL, now + HUNT_HOLD_TICKS);\n'
    '        if (sameWindow && now - tag.getLong(HUNT_SENT_AT) < HUNT_REFRESH_TICKS) return;\n'
    '        tag.putLong(HUNT_SENT_AT, now);\n'
    '        ModMessages.sendHuntPulse(player, tag.getFloat(HUNT_NEAREST));\n'
    '    }\n'
    '    private static void issueDefense(Mob mob, ServerLevel level, BlockPos pos) {\n'
)

MESSAGES_IMPORT = 'import com.carnis.mod.network.packet.ClientboundHallucinationPacket;\n'
MESSAGES_IMPORT_NEW = MESSAGES_IMPORT + 'import com.carnis.mod.network.packet.ClientboundHuntPulsePacket;\n'

MESSAGES_VERSION = '    private static final String PROTOCOL_VERSION = "3";\n'
MESSAGES_VERSION_NEW = '    private static final String PROTOCOL_VERSION = "4";\n'

MESSAGES_REGISTER = (
    '                .encoder(SyncPlayerBiomassPacket::encode)\n'
    '                .decoder(SyncPlayerBiomassPacket::decode)\n'
    '                .consumerMainThread(SyncPlayerBiomassPacket::handle)\n'
    '                .add();\n'
    '\n'
    '        registered = true;\n'
)
MESSAGES_REGISTER_NEW = (
    '                .encoder(SyncPlayerBiomassPacket::encode)\n'
    '                .decoder(SyncPlayerBiomassPacket::decode)\n'
    '                .consumerMainThread(SyncPlayerBiomassPacket::handle)\n'
    '                .add();\n'
    '\n'
    '        CHANNEL.messageBuilder(\n'
    '                        ClientboundHuntPulsePacket.class,\n'
    '                        nextPacketId(),\n'
    '                        NetworkDirection.PLAY_TO_CLIENT\n'
    '                )\n'
    '                .encoder(ClientboundHuntPulsePacket::encode)\n'
    '                .decoder(ClientboundHuntPulsePacket::decode)\n'
    '                .consumerMainThread(ClientboundHuntPulsePacket::handle)\n'
    '                .add();\n'
    '\n'
    '        registered = true;\n'
)

MESSAGES_SEND = (
    '    public static void sendHallucination(\n'
    '            ServerPlayer player,\n'
    '            ClientboundHallucinationPacket packet\n'
    '    ) {\n'
    '        Objects.requireNonNull(player, "player");\n'
    '        Objects.requireNonNull(packet, "packet");\n'
    '        ensureRegistered();\n'
    '\n'
    '        sendToPlayer(player, packet);\n'
    '    }\n'
)
MESSAGES_SEND_NEW = MESSAGES_SEND + (
    '\n'
    '    /** Пакет 7: пульс погони — рой преследует игрока; nearest — блоков до ближайшего охотника. */\n'
    '    public static void sendHuntPulse(ServerPlayer player, float nearest) {\n'
    '        Objects.requireNonNull(player, "player");\n'
    '        ensureRegistered();\n'
    '\n'
    '        CHANNEL.send(PacketDistributor.PLAYER.with(() -> player), new ClientboundHuntPulsePacket(nearest));\n'
    '    }\n'
)

SOUND_TYPES_IMPORT = (
    'import com.carnis.mod.init.ModSounds;\n'
    'import net.minecraft.world.level.block.SoundType;\n'
)
SOUND_TYPES_IMPORT_NEW = (
    'import com.carnis.mod.init.ModSounds;\n'
    'import net.minecraft.sounds.SoundEvent;\n'
    'import net.minecraft.world.level.block.SoundType;\n'
)

SOUND_TYPES_ORGANIC = (
    '    public static SoundType organic() {\n'
    '        return new SoundType(\n'
    '                1.0F,\n'
    '                1.0F,\n'
    '                ModSounds.HIVE_BLOCK_BREAK.get(),\n'
    '                ModSounds.FLESH_BLOCK_STEP.get(),\n'
    '                ModSounds.HIVE_BLOCK_PLACE.get(),\n'
    '                ModSounds.COMBAT_FLESH_HIT.get(),\n'
    '                ModSounds.FLESH_BLOCK_STEP.get()\n'
    '        );\n'
    '    }\n'
)
SOUND_TYPES_ORGANIC_NEW = (
    '    // Пакет 7 «Дальнее»: четыре типа ткани вместо одного `organic()` — у каждого свой разрыв, шаг и постановка.\n'
    '\n'
    '    /** Мягкая ткань: разрыв с «треском» ткани, мягкий шаг, мягкая постановка. */\n'
    '    public static SoundType fleshSoft() {\n'
    '        return flesh(ModSounds.FLESH_SOFT_BREAK.get(), ModSounds.FLESH_SOFT_STEP.get(), ModSounds.FLESH_SOFT_PLACE.get());\n'
    '    }\n'
    '\n'
    '    /** Плотная ткань: глухой «хлопок» разрыва, тяжёлый шаг, плотная постановка. */\n'
    '    public static SoundType fleshDense() {\n'
    '        return flesh(ModSounds.FLESH_DENSE_BREAK.get(), ModSounds.FLESH_DENSE_STEP.get(), ModSounds.FLESH_DENSE_PLACE.get());\n'
    '    }\n'
    '\n'
    '    /** Мокрая ткань: мокрый разрыв, чавкающий шаг, мокрая постановка. */\n'
    '    public static SoundType fleshWet() {\n'
    '        return flesh(ModSounds.FLESH_WET_BREAK.get(), ModSounds.FLESH_WET_STEP.get(), ModSounds.FLESH_WET_PLACE.get());\n'
    '    }\n'
    '\n'
    '    /** Окостеневшая ткань: хруст разрыва, сухой шаг, костяной стук постановки. */\n'
    '    public static SoundType fleshCrunch() {\n'
    '        return flesh(ModSounds.FLESH_CRUNCH_BREAK.get(), ModSounds.FLESH_CRUNCH_STEP.get(), ModSounds.FLESH_CRUNCH_PLACE.get());\n'
    '    }\n'
    '\n'
    '    private static SoundType flesh(SoundEvent breakSound, SoundEvent stepSound, SoundEvent placeSound) {\n'
    '        return new SoundType(1.0F, 1.0F, breakSound, stepSound, placeSound,\n'
    '                ModSounds.COMBAT_FLESH_HIT.get(), stepSound);\n'
    '    }\n'
)

MODSOUNDS_SPORE = (
    '    // Пакет 6 «Игрок»: споры выходят наружу (гранула, облако)\n'
    '    public static final RegistryObject<SoundEvent> SPORE_PUFF =\n'
    '            registerVariableRangeSound("spore_puff");\n'
)
MODSOUNDS_SPORE_NEW = MODSOUNDS_SPORE + (
    '\n'
    '    // Пакет 7 «Дальнее»: слой охоты (сервер сообщает, что рой преследует игрока) и четыре типа ткани\n'
    '    // блоков — мягкая, плотная, мокрая, хруст (разрыв, шаг, постановка)\n'
    '    public static final RegistryObject<SoundEvent> HUNT_PULSE =\n'
    '            registerVariableRangeSound("hive.hunt_pulse");\n'
    '    public static final RegistryObject<SoundEvent> FLESH_SOFT_BREAK =\n'
    '            registerVariableRangeSound("block.flesh_soft.break");\n'
    '    public static final RegistryObject<SoundEvent> FLESH_SOFT_STEP =\n'
    '            registerVariableRangeSound("block.flesh_soft.step");\n'
    '    public static final RegistryObject<SoundEvent> FLESH_SOFT_PLACE =\n'
    '            registerVariableRangeSound("block.flesh_soft.place");\n'
    '    public static final RegistryObject<SoundEvent> FLESH_DENSE_BREAK =\n'
    '            registerVariableRangeSound("block.flesh_dense.break");\n'
    '    public static final RegistryObject<SoundEvent> FLESH_DENSE_STEP =\n'
    '            registerVariableRangeSound("block.flesh_dense.step");\n'
    '    public static final RegistryObject<SoundEvent> FLESH_DENSE_PLACE =\n'
    '            registerVariableRangeSound("block.flesh_dense.place");\n'
    '    public static final RegistryObject<SoundEvent> FLESH_WET_BREAK =\n'
    '            registerVariableRangeSound("block.flesh_wet.break");\n'
    '    public static final RegistryObject<SoundEvent> FLESH_WET_STEP =\n'
    '            registerVariableRangeSound("block.flesh_wet.step");\n'
    '    public static final RegistryObject<SoundEvent> FLESH_WET_PLACE =\n'
    '            registerVariableRangeSound("block.flesh_wet.place");\n'
    '    public static final RegistryObject<SoundEvent> FLESH_CRUNCH_BREAK =\n'
    '            registerVariableRangeSound("block.flesh_crunch.break");\n'
    '    public static final RegistryObject<SoundEvent> FLESH_CRUNCH_STEP =\n'
    '            registerVariableRangeSound("block.flesh_crunch.step");\n'
    '    public static final RegistryObject<SoundEvent> FLESH_CRUNCH_PLACE =\n'
    '            registerVariableRangeSound("block.flesh_crunch.place");\n'
)

MODSOUNDS_RESERVE_COMMENT = (
    '    // Sound sets for infected mobs that have no entity class in 4.11.0 yet:\n'
    '    // registered so the sounds.json events and subtitles resolve; no call sites.\n'
)

PATCHES = {
    "client/sound/HiveAmbientSoundHandler.java": [
        (HUNT_CONSTANTS, HUNT_CONSTANTS_NEW),
        (HUNT_FIELDS, HUNT_FIELDS_NEW),
        (HUNT_TICK, HUNT_TICK_NEW),
        ("    private static void reset() {\n", HUNT_METHODS + "    private static void reset() {\n"),
        (HUNT_RESET, HUNT_RESET_NEW),
    ],
    "entity/ai/HiveSwarmCoordinator.java": [
        (COORD_IMPORTS, COORD_IMPORTS_NEW),
        (COORD_CONSTANTS, COORD_CONSTANTS_NEW),
        (COORD_TICK, COORD_TICK_NEW),
    ],
    "network/ModMessages.java": [
        (MESSAGES_IMPORT, MESSAGES_IMPORT_NEW),
        (MESSAGES_VERSION, MESSAGES_VERSION_NEW),
        (MESSAGES_REGISTER, MESSAGES_REGISTER_NEW),
        (MESSAGES_SEND, MESSAGES_SEND_NEW),
    ],
    "sound/CarnisSoundTypes.java": [
        (SOUND_TYPES_IMPORT, SOUND_TYPES_IMPORT_NEW),
        (SOUND_TYPES_ORGANIC, SOUND_TYPES_ORGANIC_NEW),
    ],
    "init/ModSounds.java": [
        (MODSOUNDS_SPORE, MODSOUNDS_SPORE_NEW),
        (MODSOUNDS_RESERVE_COMMENT, ""),
    ],
}


def patched(text, reps, name):
    for old, new in reps:
        n = text.count(old)
        if n != 1:
            raise SystemExit("%s: вхождений %d, ожидалось 1:\n%s" % (name, n, old[:200]))
        text = text.replace(old, new)
    return text


def drop_declarations(text, events, name):
    """Убрать объявления `RegistryObject<SoundEvent>` указанных событий (по одному на событие)."""
    for event in events:
        pat = re.compile(
            r'    public static final RegistryObject<SoundEvent> ([A-Z0-9_]+) =\s*'
            r'registerVariableRangeSound\("%s"\);\n' % re.escape(event))
        found = list(pat.finditer(text))
        if len(found) != 1:
            raise SystemExit("%s: объявлений %s — %d, ожидалось 1" % (name, event, len(found)))
        text = text[:found[0].start()] + text[found[0].end():]
    return text


def patch_mod_blocks(text, name):
    """У каждого из 37 блоков плоти `organic()` в его `BLOCKS.register(...)` заменяется на тип ткани."""
    left = text.count("CarnisSoundTypes.organic()")
    if left != len(P.BLOCK_TYPES):
        raise SystemExit("%s: вызовов organic() — %d, в плане блоков — %d" % (name, left, len(P.BLOCK_TYPES)))
    for const, kind in P.BLOCK_TYPES.items():
        start = re.search(r'\b%s\s*=\s*BLOCKS\.register\(' % re.escape(const), text)
        if start is None:
            raise SystemExit("%s: не найден блок %s" % (name, const))
        end = text.index(";", start.end())
        body = text[start.end():end]
        if body.count("CarnisSoundTypes.organic()") != 1:
            raise SystemExit("%s: у блока %s вызов organic() не один" % (name, const))
        body = body.replace("CarnisSoundTypes.organic()", "CarnisSoundTypes.%s()" % P.KIND_FACTORY[kind])
        text = text[:start.end()] + body + text[end:]
    if "CarnisSoundTypes.organic()" in text:
        raise SystemExit("%s: остался вызов organic()" % name)
    return text


def patch_lang(text, removed_keys, add, name):
    """Убрать ключи удалённых событий и дописать новые после последнего ключа субтитра."""
    lines = text.split("\n")
    out, dropped = [], 0
    for ln in lines:
        m = re.match(r'^  "([^"]+)": ', ln)
        if m and m.group(1) in removed_keys:
            dropped += 1
            continue
        out.append(ln)
    if dropped != len(removed_keys):
        raise SystemExit("%s: ключей удалено %d, ожидалось %d" % (name, dropped, len(removed_keys)))
    if out[-1] != "" or out[-2] != "}":
        raise SystemExit("%s: неожиданный конец файла" % name)
    last = max(i for i, ln in enumerate(out) if ln.startswith('  "carnis.subtitle.'))
    if not out[last].endswith(","):
        out[last] += ","
    new_lines = []
    for key, (en, ru) in add.items():
        value = en if name.endswith("en_us.json") else ru
        new_lines.append('  %s: %s,' % (json.dumps(key, ensure_ascii=False), json.dumps(value, ensure_ascii=False)))
    out[last + 1:last + 1] = new_lines
    text = "\n".join(out)
    data = json.loads(text)
    if len(data) != len(json.loads("\n".join(lines))) - len(removed_keys) + len(add):
        raise SystemExit("%s: число ключей не сходится" % name)
    return text


def write(out_root, rel, text):
    out = os.path.join(out_root, rel)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    print("ok", rel)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    src_root, out_root = sys.argv[1], sys.argv[2]

    # ── Java: замены ──────────────────────────────────────────────────────────
    for name, reps in PATCHES.items():
        with open(os.path.join(src_root, JAVA + name), encoding="utf-8") as fh:
            text = fh.read()
        text = patched(text, reps, name)
        if name == "init/ModSounds.java":
            text = drop_declarations(text, P.REMOVED_EVENTS, name)
        write(out_root, JAVA + name, text)

    # ── ModBlocks: 37 блоков ──────────────────────────────────────────────────
    name = "init/ModBlocks.java"
    with open(os.path.join(src_root, JAVA + name), encoding="utf-8") as fh:
        text = fh.read()
    write(out_root, JAVA + name, patch_mod_blocks(text, name))

    # ── новый файл пакета ─────────────────────────────────────────────────────
    for rel in P.NEW_JAVA_FILES:
        write(out_root, JAVA + rel, HUNT_PACKET)

    # ── lang ──────────────────────────────────────────────────────────────────
    sj = json.load(open(os.path.join(src_root, "src/main/resources/assets/carnis/sounds.json"), encoding="utf-8"))
    removed_keys = {sj[ev]["subtitle"] for ev in P.REMOVED_EVENTS}
    if len(removed_keys) != len(P.REMOVED_EVENTS):
        raise SystemExit("ключи субтитров удалённых событий не уникальны")
    for rel in P.LANG_FILES:
        with open(os.path.join(src_root, rel), encoding="utf-8") as fh:
            text = fh.read()
        write(out_root, rel, patch_lang(text, removed_keys, P.LANG_ADD, rel))

    print("файлов Java: %d (+%d новых), lang: %d" % (len(PATCHES) + 1, len(P.NEW_JAVA_FILES), len(P.LANG_FILES)))


if __name__ == "__main__":
    main()
