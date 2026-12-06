# -*- coding: utf-8 -*-
"""План Пакета 6 «Игрок» (CARNIS_Sound_Plan.md §7) — таблицы поставки.

Таблица файлов (8) лежит рядом с synth-манифестом — `03-sound/scripts/synth/variants_p6.py`:
она нужна и сборке банка, и поставке, поэтому одна на оба. Здесь — всё остальное:

  * NEW_EVENTS — пять новых событий `sounds.json`: файлы, громкость, дальность и цель
    калибровки (роль, метрика, уровень источника, ситуация, множитель кода);
  * WHISPER_VARIANTS — два варианта шёпота: их записи повторяют исходную запись `phantom_whisper`;
  * HEARTBEAT — темп, высота и громкость сердцебиения по стадиям (те же числа, что в
    `PlayerHallucinationHandler`; `verify_patch.py` сверяет их с патчем);
  * CALL_SITES — вызовы существующих событий в новых местах (снаряды, галлюцинации) для
    отчёта `levels.py`;
  * JAVA_FILES — 11 файлов Java в патче;
  * build_sounds_json() — собирает новый `sounds.json` по прежнему (Пакет 5).

Громкости новых событий заморожены здесь; `levels.py --check` пересчитывает их по файлам
и сверяет с таблицей.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB_SYNTH = os.path.normpath(os.path.join(HERE, "..", "..", "..", "scripts", "synth"))
if HUB_SYNTH not in sys.path:
    sys.path.insert(0, HUB_SYNTH)
from variants_p6 import NEW_FILES, variant_rows  # noqa: E402

PACKAGE = "4110_p6"
DATE = "2026-12-06"          # часы стенда (UTC)
N_EVENTS = 218               # 213 Пакета 5 + 5 новых
N_ENTRIES = 652              # 644 Пакета 5 + 2 варианта шёпота + 6 записей новых событий
N_FILES = 354                # 346 Пакета 5 + 8 новых файлов
N_NEW = 8
N_REF_FILES = 346

# Громкость галлюцинаций в конфиге по умолчанию (`hallucination_sound_volume`).
CONFIG_VOLUME = 0.75

# ── Новые события ─────────────────────────────────────────────────────────────
# role   — роль калибровки (уровень источника `level` — как `t_level` в калибровке Пакета 2);
# metric — метрика роли (`imp` — ударная, `rms` — среднеквадратичная, `lufs` — LUFS-M);
# sites  — где событие играет: (ситуация, множитель кода). Первая ситуация — основная.
# Громкость `volume` = 10^((level − метрика файлов)/20) / v_code, см. `levels.py`.
NEW_EVENTS = (
    dict(event="player_heartbeat", volume=0.257, atten=16,
         role="accent.heart", metric="imp", level=-24.0, sites=(("NONPOS", 0.85 * CONFIG_VOLUME),),
         what="сердцебиение игрока: один цикл «луб-дуб», не позиционное, сухое и близкое"),
    dict(event="infection_stage_1", volume=0.715, atten=16,
         role="accent.stage", metric="rms", level=-28.0, sites=(("NONPOS", CONFIG_VOLUME),),
         what="стингер перехода на стадию 1: спадающий кластер и выдох"),
    dict(event="infection_stage_2", volume=0.668, atten=16,
         role="accent.stage", metric="rms", level=-26.0, sites=(("NONPOS", CONFIG_VOLUME),),
         what="стингер перехода на стадию 2: нисходящий кластер, удар в глубине"),
    dict(event="infection_stage_3", volume=0.705, atten=16,
         role="accent.stage", metric="rms", level=-24.0, sites=(("NONPOS", CONFIG_VOLUME),),
         what="стингер перехода на стадию 3: восходящий диссонанс, ускоряющийся треск"),
    dict(event="spore_puff", volume=0.669, atten=12,
         role="projectile.soft", metric="imp", level=-18.0, sites=(("FRONT4", 1.0), ("FEET", 1.0)),
         what="споры выходят наружу: гранула попала в блок; облако накрыло игрока"),
)

# ── Шёпот: варианты из существующего файла ────────────────────────────────────
WHISPER_EVENT = "phantom_whisper"
WHISPER_VARIANTS = tuple(new for ev, _src, new in variant_rows() if ev == WHISPER_EVENT)

# ── Сердцебиение игрока по стадиям (индекс — стадия 0…4) ──────────────────────
# Файл длится 0,62 с (12,4 тика): интервал между ударами больше длины файла на всех стадиях.
HEARTBEAT = dict(
    ticks=(0, 30, 24, 19, 15),                 # тиков между ударами: 1,50 / 1,20 / 0,95 / 0,75 с
    pitch=(1.0, 0.90, 1.0, 1.08, 1.16),
    volume=(0.0, 0.5, 0.7, 0.85, 1.0),         # × громкость галлюцинаций × защита нейро-ткани
)

# ── Шёпот: случайное положение ────────────────────────────────────────────────
WHISPER = dict(distance=(1.6, 2.5), height=(0.5, 0.9), pitch=(0.85, 1.15))

# ── Существующие события в новых местах ───────────────────────────────────────
# (что, файл Java, событие, множитель кода, ситуация)
CALL_SITES = (
    dict(what="плевок плоти", java="entity/FleshSpatProjectileEntity.java", event="combat.flesh_hit",
         v_code=1.0, sit="FRONT4", ref="projectile"),
    dict(what="споровая бомба", java="entity/CarnisSporeBombEntity.java", event="pustule_burst",
         v_code=1.0, sit="FRONT4", ref="burst"),
    dict(what="споровая гранула", java="entity/SporePelletEntity.java", event="spore_puff",
         v_code=1.0, sit="FRONT4", ref="projectile.soft"),
    dict(what="кислотный плевок", java="entity/AcidLobProjectile.java", event="acid_splash",
         v_code=1.0, sit="FRONT4", ref="burst"),
    dict(what="костяная игла", java="entity/BoneNeedleProjectile.java", event="entity.dart.hit",
         v_code=1.0, sit="FRONT4", ref="projectile"),
    dict(what="бронебойная стрела", java="entity/CarnisPiercingArrow.java", event="combat.block_stab",
         v_code=1.0, sit="FRONT4", ref="projectile"),
    dict(what="споровое облако (контакт)", java="entity/HiveSporeCloudEntity.java", event="spore_puff",
         v_code=1.0, sit="FEET", ref="projectile.soft"),
    dict(what="лужа кислоты (контакт)", java="entity/AcidPuddleEntity.java", event="acid_splash",
         v_code=0.8, sit="FEET", ref="projectile.soft"),
    dict(what="шёпот (галлюцинация)", java="client/PlayerHallucinationHandler.java", event="phantom_whisper",
         v_code=CONFIG_VOLUME, sit="BEHIND", ref="hallucination"),
    dict(what="шипение крипера (галлюцинация)", java="client/PlayerHallucinationHandler.java",
         event="phantom_creeper", v_code=CONFIG_VOLUME, sit="BEHIND", ref="hallucination"),
)
# Цель роли в ситуации вызова — слышимый уровень (как `t_heard_target` в калибровке Пакета 2):
#   * роли калибровки `projectile` / `burst` заданы уровнем источника `t_level` и множителем
#     `t_need_eff` события-эталона, дальность 16 — отсюда цель в ситуации;
#   * `hallucination` — слышимая LUFS-M за спиной: берётся `t_heard_target` самого события;
#   * `projectile.soft` — новая роль Пакета 6: уровень источника −18,0 (на 2,7 дБ тише дротика),
#     цель в ситуации считается с дальностью самого события.
ROLE_REF = {"projectile": ("imp", -15.3, "entity.dart.hit"), "burst": ("imp", -15.5, "pustule_burst")}
ROLE_NEW = {"projectile.soft": ("imp", -18.0)}

JAVA_FILES = (
    "init/ModSounds.java",
    "client/PlayerHallucinationHandler.java",
    "entity/FleshSpatProjectileEntity.java",
    "entity/CarnisSporeBombEntity.java",
    "entity/SporePelletEntity.java",
    "entity/AcidLobProjectile.java",
    "entity/BoneNeedleProjectile.java",
    "entity/CarnisPiercingArrow.java",
    "entity/HiveSporeCloudEntity.java",
    "entity/AcidPuddleEntity.java",
    "entity/ai/MiasmaAuraGoal.java",
)

# ── Сборка sounds.json ────────────────────────────────────────────────────────
_KEY_ORDER = ("name", "volume", "pitch", "stream", "weight", "attenuation_distance")


def _ordered(e):
    """Запись в каноническом порядке ключей (name, volume, pitch, stream, weight, attenuation_distance)."""
    out = {k: e[k] for k in _KEY_ORDER if k in e}
    out.update({k: v for k, v in e.items() if k not in out})
    return out


def new_event_files():
    """{новое событие: [файлы]} — из таблицы файлов Пакета 6."""
    out = {}
    for f in NEW_FILES:
        out.setdefault(f["event"], []).append(f["rel"])
    return out


def build_sounds_json(prev):
    """Новый `sounds.json` по прежнему (Пакет 5): порядок событий сохраняется.

    `phantom_whisper` получает записи вариантов — копии исходной записи с другим именем файла;
    пять новых событий добавляются в конец. Остальные 212 событий не меняются.
    """
    out = {}
    for ev, body in prev.items():
        entries = [dict(e) for e in body["sounds"]]
        if ev == WHISPER_EVENT:
            src = body["sounds"][0]
            for rel in WHISPER_VARIANTS:
                e = dict(src)
                e["name"] = "carnis:" + rel[:-4]
                entries.append(_ordered(e))
        out[ev] = {"subtitle": body["subtitle"], "sounds": entries}
    files = new_event_files()
    for spec in NEW_EVENTS:
        out[spec["event"]] = {
            "subtitle": "carnis.subtitle." + spec["event"],
            "sounds": [_ordered({"name": "carnis:" + rel[:-4], "volume": spec["volume"],
                                 "attenuation_distance": spec["atten"]}) for rel in files[spec["event"]]],
        }
    return out


def p6_rows():
    """[(событие, исходный файл или материал, новый файл)] — все восемь файлов Пакета 6."""
    return variant_rows() + [(f["event"], f["material"], f["rel"]) for f in NEW_FILES]
