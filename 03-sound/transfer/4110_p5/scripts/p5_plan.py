# -*- coding: utf-8 -*-
"""План Пакета 5 «Разнообразие» (CARNIS_Sound_Plan.md §6) — таблицы поставки.

Таблица вариантов (70 файлов) лежит рядом с synth-манифестом — `03-sound/scripts/synth/variants_p5.py`:
она нужна и сборке банка, и поставке, поэтому одна на обоих. Здесь — всё остальное:

  * PITCH — вариация высоты в `sounds.json`: 29 событий без вариаций (приложение А3),
    29 голосов Пакета 2 и 28 голосов Пакета 1 (волна 2) — по три записи на файл
    (ниже / как было / выше). В 1.20.1 `pitch` в `sounds.json` — только число, поэтому
    диапазон задаётся тремя записями, как и написано в §6.
  * ATTEN — дальность слышимости (`attenuation_distance`) у всех 213 событий: большие
    20–32 блока, мелкие 8–12, остальные 16 (значение движка по умолчанию, записано явно).
  * RECAL — множители громкости для событий, у которых банк Пакета 4 и новая дальность
    сдвинули слышимый уровень больше чем на 1 дБ (перекалибровка, `recalibrate.py`).
  * build_sounds_json() — собирает новый `sounds.json` по прежнему (Пакет 2).

Все скрипты поставки читают таблицы отсюда.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB_SYNTH = os.path.normpath(os.path.join(HERE, "..", "..", "..", "scripts", "synth"))
if HUB_SYNTH not in sys.path:
    sys.path.insert(0, HUB_SYNTH)
from variants_p5 import (  # noqa: E402
    P2_VOICES, VARIANT_OVERRIDES, VARIANT_SETS, VOICE_VARIANT_ROLES, VOICE_VARIANTS, WAVE2_MOBS, WAVE2_ROLES,
    p2_voice_events, variant_names, variant_rows, variants_by_event, wave2_voice_events,
)

PACKAGE = "4110_p5"
DATE = "2026-12-05"

# ── Вариация высоты ───────────────────────────────────────────────────────────
# Приложение А3 плана: 29 событий «один файл, высота всегда 1,0».
A3_EVENTS = (
    "amalgamation_fuse", "block.purifier_lamp.ignite", "block.synapse_node.pulse", "bone_deflect",
    "creeper_rupture", "entity.incubation_cyst.ambient", "entity.incubation_cyst.rupture",
    "entity.pustule_grenade.impact", "entity.pustule_grenade.throw", "entity.sinew_shield.block",
    "heartbeat_loop", "hive.ambient_tonal_stinger", "hive.detail_bubbles", "hive.detail_creak",
    "hive.detail_membrane", "hive.detail_scuttle", "hive.eye_screech", "hive.heartbeat",
    "item.bone_scythe.hit", "item.bone_scythe.swing", "item.inoculator.fire", "item.ossified_scythe.hit",
    "item.ossified_scythe.swing", "item.purification_vial.break", "item.purifier.ignite",
    "phantom_footsteps", "pustule_burst", "synapse_rupture", "synapse_shock",
)
# Разброс (± доля от базовой высоты) — по характеру звука: тональному стингеру и
# сердцебиению хватает ±3…4 %, ударам и деталям атмосферы — до ±8…10 %.
A3_SPREAD = {
    "hive.ambient_tonal_stinger": 0.03, "heartbeat_loop": 0.04,
    "hive.heartbeat": 0.05, "hive.eye_screech": 0.05, "amalgamation_fuse": 0.05,
    "block.synapse_node.pulse": 0.05, "entity.incubation_cyst.ambient": 0.05,
    "creeper_rupture": 0.06, "entity.incubation_cyst.rupture": 0.06,
    "block.purifier_lamp.ignite": 0.06, "item.inoculator.fire": 0.06, "item.purifier.ignite": 0.06,
    "phantom_footsteps": 0.06,
    "bone_deflect": 0.08, "entity.pustule_grenade.impact": 0.08, "entity.pustule_grenade.throw": 0.08,
    "entity.sinew_shield.block": 0.08, "item.bone_scythe.hit": 0.08, "item.bone_scythe.swing": 0.08,
    "item.ossified_scythe.hit": 0.08, "item.ossified_scythe.swing": 0.08,
    "item.purification_vial.break": 0.08, "pustule_burst": 0.08, "synapse_rupture": 0.08,
    "synapse_shock": 0.08,
    "hive.detail_bubbles": 0.10, "hive.detail_creak": 0.10, "hive.detail_membrane": 0.10,
    "hive.detail_scuttle": 0.10,
}
VOICE_SPREAD = 0.06


def pitch_spread(ev):
    """Разброс высоты события (доля) или None, если вариации не будет."""
    if ev in A3_SPREAD:
        return A3_SPREAD[ev]
    if ev in p2_voice_events() or ev in wave2_voice_events():
        return VOICE_SPREAD
    return None


def pitch_events():
    """События с вариацией высоты: 29 (А3) + 29 (голоса Пакета 2) + 28 (голоса Пакета 1)."""
    return list(A3_EVENTS) + p2_voice_events() + wave2_voice_events()


def pitches(base, spread):
    """Три высоты: ниже базовой, базовая, выше. Округление до 0,01."""
    return (round(base * (1.0 - spread), 2), round(float(base), 2), round(base * (1.0 + spread), 2))


# ── Дальность слышимости ──────────────────────────────────────────────────────
ATTEN_DEFAULT = 16          # значение движка 1.20.1 по умолчанию
ATTEN_BIG = {
    # 32 — рёв, тревога, подрыв крипера, обрушение амальгама, стингеры
    "amalgam_roar": 32, "hive.alarm": 32, "hive.spawn_creeper_detonate": 32, "hive.amalgam_slam": 32,
    "hive.zone_stinger_deep": 32, "hive.zone_stinger_intensify": 32, "hive.zone_stinger_release": 32,
    "hive.ambient_tonal_stinger": 32,
    # 28 — удары амальгама, его гибель, крик глаза
    "amalgam_smash": 28, "flesh_amalgam_death": 28, "hive.eye_screech": 28,
    # 24 — гибель и тяжёлый хурт существ Улья, их тревога, слияние, разрыв крипера, пульс Улья
    "hive.spawn_death": 24, "hive.spawn_hurt_critical": 24, "hive.spawn_alert": 24,
    "flesh_amalgam_hurt": 24, "amalgamation_fuse": 24, "creeper_rupture": 24, "hive.pulse": 24,
    # 20 — тяжёлые шаги и дыхание амальгама, атака существа Улья
    "amalgam_step": 20, "hive.amalgam_breath": 20, "hive.spawn_attack": 20,
}
ATTEN_SMALL = {
    # 8 — шаги и взмахи
    "flesh_block_step": 8, "item.bone_scythe.swing": 8, "item.ossified_scythe.swing": 8,
    # 10 — установка блоков, бросок, зажигание, работа очистителя, удары кос, попадание дротика
    "hive.block_place": 10, "block.hive_membrane.place": 10, "entity.pustule_grenade.throw": 10,
    "item.purifier.ignite": 10, "block.purifier_lamp.ignite": 10,
    "item.purifier.loop": 10, "entity.dart.hit": 10,
    "item.bone_scythe.hit": 10, "item.ossified_scythe.hit": 10,
    # 12 — удары, отскоки, мелкие всплески и импульсы блоков
    "combat.flesh_hit": 12, "combat.armor_deflect": 12, "combat.block_stab": 12,
    "bone_deflect": 12, "entity.sinew_shield.block": 12,
    "acid_splash": 12, "digestor_churn": 12, "organic_creak": 12, "pulsing_heart_beat": 12,
    "synapse_rupture": 12, "synapse_shock": 12, "block.synapse_node.pulse": 12,
    "block.hive_membrane.step": 12, "item.inoculator.fire": 12, "entity.incubation_cyst.ambient": 12,
    "entity.pustule_grenade.impact": 12,
}
# События, которым план §6 давал меньшую дальность, но она оставлена на 16 из-за уровня
# на банке Пакета 4 (см. reports/recalibration.txt и README, раздел «Отклонения от плана»):
#   item.purification_vial.break — план 12; ударная метрика файла на 5,4 дБ ниже паспорта Пакета 2,
#   громкость упёрлась в 1,0, и с 12 блоками событие ушло бы к самой границе допуска (−2,79 дБ).
ATTEN_HELD = ("item.purification_vial.break",)


def attenuation(ev):
    """Дальность слышимости события в блоках."""
    if ev in ATTEN_BIG:
        return ATTEN_BIG[ev]
    if ev in ATTEN_SMALL:
        return ATTEN_SMALL[ev]
    return ATTEN_DEFAULT


# ── Перекалибровка громкости ─────────────────────────────────────────────────
# Множитель для всех записей события: громкость = round(прежняя × k, 3).
# Считается `recalibrate.py` по банку Пакета 5 и калибровке Пакета 2; здесь заморожен.
RECAL = {
    "acid_splash": 1.4008,
    "amalgam_step": 0.7929,
    "amalgamation_fuse": 0.8573,
    "block.hive_membrane.place": 1.3720,
    "bone_deflect": 1.2349,
    "combat.armor_deflect": 1.0386,
    "combat.block_stab": 1.2388,
    "combat.flesh_hit": 1.1236,
    "combat.flesh_hit_deep": 1.2810,
    "digestor_churn": 1.2284,
    "entity.incubation_cyst.ambient": 1.2048,
    "entity.incubation_cyst.rupture": 1.2402,
    "entity.pustule_grenade.impact": 1.1721,
    "entity.sinew_shield.block": 1.3847,
    "flesh_amalgam_death": 0.8327,
    "hive.alarm": 0.6052,
    "hive.amalgam_breath": 0.7780,
    "hive.ambient": 0.5866,
    "hive.ambient_close": 0.6265,
    "hive.ambient_deep": 0.7744,
    "hive.ambient_threshold": 0.5411,
    "hive.block_place": 1.3155,
    "hive.detail_bubbles": 0.7835,
    "hive.detail_creak": 0.7145,
    "hive.detail_flow": 0.8377,
    "hive.detail_membrane": 0.7039,
    "hive.detail_scuttle": 0.8495,
    "hive.eye_screech": 0.6969,
    "hive.heartbeat": 0.8124,
    "hive.pulse": 0.8275,
    "hive.spawn_alert": 0.8558,
    "hive.spawn_attack": 1.4736,
    "hive.spawn_creeper_crawl": 1.3683,
    "hive.spawn_creeper_detonate": 1.1820,
    "hive.spawn_hurt_critical": 1.2118,
    "hive.spawn_skeleton_blade": 1.3097,
    "hive.zone_stinger_deep": 0.7695,
    "hive.zone_stinger_release": 0.7145,
    "item.bone_scythe.hit": 1.4350,
    "item.bone_scythe.swing": 1.2861,
    "item.inoculator.fire": 1.3338,
    "item.ossified_scythe.swing": 1.1730,
    "item.purification_vial.break": 1.5408,
    "pustule_burst": 1.3457,
    "synapse_rupture": 1.2715,
    "synapse_shock": 1.4415,
}
RECAL_TRIGGER_DB = 1.0
# Трим запаса под «толпу» k=2 (шаг 2 `recalibrate.py`), уже включённый в множитель выше.
# Перекалибровка подняла громкость `combat.armor_deflect` на 2,33 дБ (ударная метрика файлов
# Пакета 4 на 1,76 дБ ниже паспорта Пакета 2, дальность 12 вместо 16 — ещё −0,57 дБ), и две
# одновременные копии события стали давать до +1,5 dBTP. Трим −2,00 дБ держит пик суммы ниже
# −0,3 dBTP на 20 000 розыгрышах; отклонение Г5 при этом −2,48 дБ (окно ±3 дБ).
RECAL_TRIM_DB = {"combat.armor_deflect": 2.00}


# ── Сборка sounds.json ────────────────────────────────────────────────────────
_KEY_ORDER = ("name", "volume", "pitch", "stream", "weight", "attenuation_distance")


def _entry_name(entry):
    return entry["name"].split(":", 1)[-1] + ".ogg"


def _ordered(e):
    """Запись в каноническом порядке ключей (name, volume, pitch, stream, weight, attenuation_distance)."""
    out = {k: e[k] for k in _KEY_ORDER if k in e}
    out.update({k: v for k, v in e.items() if k not in out})
    return out


def build_sounds_json(prev, volume_fix=True):
    """Новый sounds.json по прежнему (Пакет 2): порядок событий сохраняется.

    Для каждого события: исходные записи (в прежнем порядке) + записи вариантов;
    у событий с вариацией высоты каждая запись повторяется трижды с разной высотой;
    в каждую запись добавляется `attenuation_distance`; громкости умножаются на RECAL[событие].
    `volume_fix=False` — собрать без перекалибровки (для `recalibrate.py`).
    """
    out = {}
    vmap = variants_by_event()
    for ev, body in prev.items():
        entries = []
        k = RECAL.get(ev, 1.0) if volume_fix else 1.0
        for src in body["sounds"]:
            names = [src["name"]] + ["carnis:" + n[:-4] for n in vmap.get(ev, {}).get(_entry_name(src), [])]
            for name in names:
                spread = pitch_spread(ev)
                base = src.get("pitch", 1.0)
                for p in (pitches(base, spread) if spread else (base,)):
                    e = {}
                    for key, v in src.items():
                        e[key] = name if key == "name" else (p if key == "pitch" else v)
                    if spread and "pitch" not in e:
                        e["pitch"] = p
                    if k != 1.0:
                        e["volume"] = round(float(e.get("volume", 1.0)) * k, 3)
                    e["attenuation_distance"] = attenuation(ev)
                    entries.append(_ordered(e))
        out[ev] = {"subtitle": body["subtitle"], "sounds": entries}
    return out


def file_entries(sj):
    """{событие: [(файл, запись)]} — все записи sounds.json."""
    return {ev: [(_entry_name(e), e) for e in body["sounds"]] for ev, body in sj.items()}
