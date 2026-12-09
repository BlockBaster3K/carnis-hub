# -*- coding: utf-8 -*-
"""План Пакета 7 «Дальнее» (CARNIS_Sound_Plan.md §8) — таблицы поставки.

Таблица файлов (5) лежит рядом с synth-манифестом — `03-sound/scripts/synth/variants_p7.py`:
она нужна и сборке банка, и поставке, поэтому одна на оба. Здесь — всё остальное:

  * HUNT — слой охоты: событие, громкость и числа, которые проверяет `verify_patch.py`;
  * MATERIAL_EVENTS — двенадцать событий четырёх типов ткани (разрыв, шаг, постановка);
  * BLOCK_TYPES — какому из 37 блоков плоти какой тип достаётся;
  * REMOVED_EVENTS — 77 событий, которые убираются из мода (резерв + `hive.block_place`);
  * LANG_ADD — ключи субтитров, которых не было в `en_us` / `ru_ru` (5 Пакета 6 + 13 новых);
  * JAVA_FILES / NEW_JAVA_FILES — шесть изменённых файлов Java и один новый;
  * build_sounds_json() — собирает новый `sounds.json` по прежнему (Пакет 6).

Громкости новых событий заморожены здесь; `levels.py --check` пересчитывает их по файлам
и сверяет с таблицей. Все громкости лежат в 0,05…1,00 — правило Пакета 5.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB_SYNTH = os.path.normpath(os.path.join(HERE, "..", "..", "..", "scripts", "synth"))
if HUB_SYNTH not in sys.path:
    sys.path.insert(0, HUB_SYNTH)
from variants_p7 import NEW_FILES, p7_files  # noqa: E402

PACKAGE = "4110_p7"
DATE = "2026-12-06"          # часы стенда (UTC)
N_EVENTS = 154               # 218 Пакета 6 − 77 удалённых + 13 новых
N_ENTRIES = 611              # 652 − 79 записей удалённых событий + 2 (слой охоты) + 36 (материалы)
N_FILES = 283                # 354 − 76 файлов резерва + 5 новых файлов
N_NEW = 5
N_REMOVED_EVENTS = 77
N_REMOVED_FILES = 76

# ── Слой охоты ────────────────────────────────────────────────────────────────
# Сервер шлёт `ClientboundHuntPulsePacket` не чаще раза в 10 тиков, пока у моба роя
# цель — игрок; клиент гасит слой сам, если пакетов нет 40 тиков.
HUNT = dict(
    event="hive.hunt_pulse",
    volume=0.288,            # = 10^((level − rms файлов − панорама)/20) / 0,85, см. levels.py
    atten=16,
    metric="rms",
    level=-34.4,             # слышимый уровень (NONPOS, с панорамой): как у слоя `hive.ambient_close` в игре
    level_far=-40.4,         # охотник дальше 28 блоков: на 6 дБ тише (как фоновая подложка)
    v_code=0.85,             # потолок HiveAmbientSoundInstance
    v_code_far=0.425,        # HUNT_FAR_FACTOR × HUNT_VOLUME
    # числа в коде (HiveSwarmCoordinator / HiveAmbientSoundHandler) — сверяет verify_patch.py
    server_radius=32.0,      # блоков: дальше охотник не считается
    server_hold_ticks=40,    # окно «роя преследует» после последней отметки
    server_refresh_ticks=10, # не чаще одного пакета в 10 тиков
    client_signal_ticks=40,  # без пакета столько тиков слой гаснет
    near_distance=8.0,       # ближе — слой на полной громкости
    far_distance=28.0,       # дальше — на HUNT_FAR_FACTOR
    far_factor=0.5,
    protocol_version="4",    # было "3": добавлен тип пакета
)

# ── Материалы блоков: четыре типа ткани ───────────────────────────────────────
# Файл каждого события один; три записи с разной высотой дают вариацию (как `hive.heartbeat`).
PITCHES = (0.94, 1.0, 1.06)
# Роль калибровки: событие-эталон, ситуация, запас (дБ) и множитель кода SoundType.
#   break/place — (volume + 1) / 2 = 1,0; step — volume × 0,15 (Entity.playStepSound).
# Цель роли = t_heard_target эталона + запас: break −22,8; place −22,2; step −31,3 дБ.
# У событий шага ключа `volume` нет (= 1,0): множитель кода 0,15 фиксирован, а запись не может
# быть больше 1,0 (правило Пакета 5), поэтому до цели роли не дотянуть — как и эталон
# `flesh_block_step`, который в игре стоит на −33,5 дБ. Уровни шагов — в `levels.py`.
ROLE_REF = {
    "break": dict(ref="hive.block_break", sit="BLOCK", headroom=-3.0, v_code=1.0),
    "place": dict(ref="hive.block_place", sit="BLOCK", headroom=-2.0, v_code=1.0),
    "step": dict(ref="flesh_block_step", sit="FEET", headroom=0.0, v_code=0.15),
}
MATERIAL_EVENTS = (
    dict(event="block.flesh_soft.break", kind="soft", slot="break",
         file="block/hive_block_break_01_tear.ogg", volume=0.471, atten=16),
    dict(event="block.flesh_soft.step", kind="soft", slot="step",
         file="flesh/flesh_block_step_01.ogg", volume=None, atten=8),
    dict(event="block.flesh_soft.place", kind="soft", slot="place",
         file="block/hive_block_place_01_soft.ogg", volume=0.745, atten=10),
    dict(event="block.flesh_dense.break", kind="dense", slot="break",
         file="block/hive_block_break_02_pop.ogg", volume=0.388, atten=16),
    dict(event="block.flesh_dense.step", kind="dense", slot="step",
         file="flesh/flesh_block_step_04.ogg", volume=None, atten=8),
    dict(event="block.flesh_dense.place", kind="dense", slot="place",
         file="block/hive_block_place_02_dense.ogg", volume=0.652, atten=10),
    dict(event="block.flesh_wet.break", kind="wet", slot="break",
         file="block/hive_block_break_04_wet.ogg", volume=0.507, atten=16),
    dict(event="block.flesh_wet.step", kind="wet", slot="step",
         file="flesh/flesh_block_step_02.ogg", volume=None, atten=8),
    dict(event="block.flesh_wet.place", kind="wet", slot="place",
         file="block/hive_block_place_03_wet.ogg", volume=0.669, atten=10),
    dict(event="block.flesh_crunch.break", kind="crunch", slot="break",
         file="block/hive_block_break_03_crunch.ogg", volume=0.362, atten=16),
    dict(event="block.flesh_crunch.step", kind="crunch", slot="step",
         file="flesh/flesh_block_step_03.ogg", volume=None, atten=8),
    dict(event="block.flesh_crunch.place", kind="crunch", slot="place",
         file="block/hive_block_place_04_crunch.ogg", volume=0.648, atten=10),
)
KINDS = ("soft", "dense", "wet", "crunch")
# Фабрика CarnisSoundTypes ↔ константы ModSounds.
KIND_FACTORY = {"soft": "fleshSoft", "dense": "fleshDense", "wet": "fleshWet", "crunch": "fleshCrunch"}
KIND_CONST = {"soft": "FLESH_SOFT", "dense": "FLESH_DENSE", "wet": "FLESH_WET", "crunch": "FLESH_CRUNCH"}

# 37 блоков плоти (все, что были на `CarnisSoundTypes.organic()`).
BLOCK_TYPES = {
    # мягкая ткань
    "FLESH_VEINS": "soft", "BIOMASS_REMAINS": "soft", "FLESH_BULB": "soft", "CREEPING_TENDRILS": "soft",
    "SPORE_SPROUT": "soft", "SPORE_BLOOMER": "soft", "CARNIS_WEB": "soft", "NEURAL_MOSS": "soft",
    "LIVING_FLESH": "soft", "SPORE_TENDRILS": "soft", "SPORE_TENDRILS_PLANT": "soft",
    "SPORE_MEMBRANE_LEAVES": "soft",
    # плотная ткань
    "SINEW_SPIKES": "dense", "NERVE_PILLAR": "dense", "FIREPROOF_FLESH": "dense", "PULSING_HEART": "dense",
    "SYNAPSE_NODE": "dense", "NERVE_DOME_SHELL": "dense", "NERVE_DOME_CORE": "dense", "EYE_RELAY": "dense",
    "SYNAPTIC_PYLON": "dense",
    # мокрая ткань
    "TAINTED_SLUDGE": "wet", "PUSTULE_CLUSTER": "wet", "STOMACH_POOL": "wet", "HIVE_EYE": "wet",
    "INCUBATION_CYST": "wet", "GASTRIC_ACID": "wet", "ACID_FLESH": "wet", "ABYSSAL_MAW": "wet",
    "ALL_SEEING_EYE": "wet",
    # твёрдая ткань (хруст)
    "CHARRED_FLESH": "crunch", "OSSIFIED_FLESH": "crunch", "SPIRE_FLESH": "crunch", "SENTINEL_SPIRE": "crunch",
    "THORN_WHIP": "crunch", "THORN_WHIP_TIP": "crunch", "RIB_BARRICADE": "crunch",
}

# ── Чистка резерва ────────────────────────────────────────────────────────────
# 76 событий без вызовов в коде (те же, что `used != True` в калибровке Пакета 2) и
# `hive.block_place`, у которого после перехода на четыре типа не остаётся вызовов.
# Файлы `hive.block_place` (soft/dense/wet) остаются в пакете: их играют новые события.
REMOVED_EVENTS = (
    "entity.infected_blaze.ambient",
    "entity.infected_blaze.attack",
    "entity.infected_blaze.death",
    "entity.infected_blaze.hurt",
    "entity.infected_bogged.ambient",
    "entity.infected_bogged.attack",
    "entity.infected_bogged.death",
    "entity.infected_bogged.hurt",
    "entity.infected_breeze.ambient",
    "entity.infected_breeze.attack",
    "entity.infected_breeze.death",
    "entity.infected_breeze.hurt",
    "entity.infected_cave_spider.attack",
    "entity.infected_creaking.attack",
    "entity.infected_drowned.ambient",
    "entity.infected_drowned.attack",
    "entity.infected_drowned.death",
    "entity.infected_drowned.hurt",
    "entity.infected_elder_guardian.ambient",
    "entity.infected_elder_guardian.attack",
    "entity.infected_elder_guardian.death",
    "entity.infected_elder_guardian.hurt",
    "entity.infected_endermite.attack",
    "entity.infected_ghast.ambient",
    "entity.infected_ghast.attack",
    "entity.infected_ghast.death",
    "entity.infected_ghast.hurt",
    "entity.infected_guardian.ambient",
    "entity.infected_guardian.attack",
    "entity.infected_guardian.death",
    "entity.infected_guardian.hurt",
    "entity.infected_hoglin.ambient",
    "entity.infected_hoglin.attack",
    "entity.infected_hoglin.death",
    "entity.infected_hoglin.hurt",
    "entity.infected_illusioner.ambient",
    "entity.infected_illusioner.attack",
    "entity.infected_illusioner.death",
    "entity.infected_illusioner.hurt",
    "entity.infected_magma_cube.ambient",
    "entity.infected_magma_cube.attack",
    "entity.infected_phantom.ambient",
    "entity.infected_phantom.attack",
    "entity.infected_piglin.ambient",
    "entity.infected_piglin.attack",
    "entity.infected_piglin.death",
    "entity.infected_piglin.hurt",
    "entity.infected_piglin_brute.ambient",
    "entity.infected_piglin_brute.attack",
    "entity.infected_piglin_brute.death",
    "entity.infected_piglin_brute.hurt",
    "entity.infected_shulker.ambient",
    "entity.infected_shulker.attack",
    "entity.infected_shulker.death",
    "entity.infected_shulker.hurt",
    "entity.infected_silverfish.attack",
    "entity.infected_stray.attack",
    "entity.infected_vex.attack",
    "entity.infected_warden.attack",
    "entity.infected_wither.ambient",
    "entity.infected_wither.attack",
    "entity.infected_wither.death",
    "entity.infected_wither.hurt",
    "entity.infected_wither_skeleton.ambient",
    "entity.infected_wither_skeleton.attack",
    "entity.infected_wither_skeleton.death",
    "entity.infected_wither_skeleton.hurt",
    "entity.infected_zoglin.ambient",
    "entity.infected_zoglin.attack",
    "entity.infected_zoglin.death",
    "entity.infected_zoglin.hurt",
    "entity.infected_zombie_villager.ambient",
    "entity.infected_zombie_villager.attack",
    "entity.infected_zombie_villager.death",
    "entity.infected_zombie_villager.hurt",
    "flamethrower_fire",
    "hive.block_place",
)

# ── Субтитры ──────────────────────────────────────────────────────────────────
# Ключ субтитра в `sounds.json` — `carnis.subtitle.<событие с точками → подчёркивания>`.
LANG_ADD = {
    # Пакет 6: ключей не было (события добавлены, lang-файлы не трогались)
    "carnis.subtitle.player_heartbeat": ("Your heartbeat", "Твоё сердцебиение"),
    "carnis.subtitle.infection_stage_1": ("Infection takes hold", "Заражение закрепляется"),
    "carnis.subtitle.infection_stage_2": ("Infection spreads", "Заражение распространяется"),
    "carnis.subtitle.infection_stage_3": ("Infection takes over", "Заражение берёт верх"),
    "carnis.subtitle.spore_puff": ("Spores burst out", "Споры вырываются наружу"),
    # Пакет 7
    "carnis.subtitle.hive_hunt_pulse": ("The swarm is hunting", "Рой преследует"),
    "carnis.subtitle.block_flesh_soft_break": ("Soft flesh tears", "Мягкая плоть разрывается"),
    "carnis.subtitle.block_flesh_soft_step": ("Footsteps squelch through soft flesh", "Шаги хлюпают по мягкой плоти"),
    "carnis.subtitle.block_flesh_soft_place": ("Soft flesh is placed", "Установлена мягкая плоть"),
    "carnis.subtitle.block_flesh_dense_break": ("Dense flesh tears", "Плотная плоть разрывается"),
    "carnis.subtitle.block_flesh_dense_step": ("Footsteps thud on dense flesh", "Шаги глухо стучат по плотной плоти"),
    "carnis.subtitle.block_flesh_dense_place": ("Dense flesh is placed", "Установлена плотная плоть"),
    "carnis.subtitle.block_flesh_wet_break": ("Wet flesh tears", "Мокрая плоть разрывается"),
    "carnis.subtitle.block_flesh_wet_step": ("Footsteps splash through wet flesh", "Шаги чавкают по мокрой плоти"),
    "carnis.subtitle.block_flesh_wet_place": ("Wet flesh is placed", "Установлена мокрая плоть"),
    # «хруст»: обугленная, окостенелая, плоть иглы, шипастая плета, рёберный бастион — общее
    # свойство не «окостенение», а твёрдость и хрупкость: в субтитрах «твёрдая плоть» / hard flesh
    "carnis.subtitle.block_flesh_crunch_break": ("Hard flesh cracks", "Твёрдая плоть трескается"),
    "carnis.subtitle.block_flesh_crunch_step": ("Footsteps crunch on hard flesh", "Шаги хрустят по твёрдой плоти"),
    "carnis.subtitle.block_flesh_crunch_place": ("Hard flesh is placed", "Установлена твёрдая плоть"),
}
LANG_FILES = (
    "src/generated/resources/assets/carnis/lang/en_us.json",
    "src/generated/resources/assets/carnis/lang/ru_ru.json",
)

# ── Код ───────────────────────────────────────────────────────────────────────
JAVA_FILES = (
    "init/ModSounds.java",
    "init/ModBlocks.java",
    "sound/CarnisSoundTypes.java",
    "client/sound/HiveAmbientSoundHandler.java",
    "entity/ai/HiveSwarmCoordinator.java",
    "network/ModMessages.java",
)
NEW_JAVA_FILES = (
    "network/packet/ClientboundHuntPulsePacket.java",
)

# ── Сборка sounds.json ────────────────────────────────────────────────────────
_KEY_ORDER = ("name", "volume", "pitch", "stream", "weight", "attenuation_distance")


def subtitle(event):
    return "carnis.subtitle." + event.replace(".", "_")


def _ordered(e):
    """Запись в каноническом порядке ключей (name, volume, pitch, stream, weight, attenuation_distance)."""
    out = {k: e[k] for k in _KEY_ORDER if k in e}
    out.update({k: v for k, v in e.items() if k not in out})
    return out


def hunt_files():
    return [f["rel"] for f in NEW_FILES if f["event"] == HUNT["event"]]


def build_sounds_json(prev):
    """Новый `sounds.json` по прежнему (Пакет 6): порядок оставшихся событий сохраняется.

    Удаляются 77 событий `REMOVED_EVENTS`; в конец добавляются слой охоты и двенадцать
    событий материалов (по три записи с разной высотой у каждого).
    """
    removed = set(REMOVED_EVENTS)
    out = {}
    for ev, body in prev.items():
        if ev in removed:
            continue
        out[ev] = {"subtitle": body["subtitle"], "sounds": [dict(e) for e in body["sounds"]]}
    out[HUNT["event"]] = {
        "subtitle": subtitle(HUNT["event"]),
        "sounds": [_ordered({"name": "carnis:" + rel[:-4], "volume": HUNT["volume"], "stream": False,
                             "attenuation_distance": HUNT["atten"]}) for rel in hunt_files()],
    }
    for m in MATERIAL_EVENTS:
        entries = []
        for pitch in PITCHES:
            e = {"name": "carnis:" + m["file"][:-4], "pitch": pitch, "attenuation_distance": m["atten"]}
            if m["volume"] is not None:
                e["volume"] = m["volume"]
            entries.append(_ordered(e))
        out[m["event"]] = {"subtitle": subtitle(m["event"]), "sounds": entries}
    return out


def p7_rows():
    """[(событие, исходный файл или материал, новый файл)] — все пять файлов Пакета 7."""
    return [(f["event"], f["material"], f["rel"]) for f in NEW_FILES]


def new_files():
    return p7_files()
