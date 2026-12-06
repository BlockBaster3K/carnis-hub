# -*- coding: utf-8 -*-
"""Пакет 5 «Разнообразие»: таблица вариантов (70 новых файлов банка).

Вариант — тот же рецепт и те же параметры, что у исходного файла, но своё имя файла:
зерно генератора выводится из имени (`core.rng_for`), поэтому получается другой дубль
того же звука. Длительность, целевая LUFS-M и потолок пика берутся у исходного файла
(`build.py`: паспорт варианта = паспорт исходника).

Таблица — единственный источник и для сборки банка (`manifest.py`), и для поставки
(`transfer/4110_p5/scripts/p5_plan.py`).
"""
import re

# (событие, исходный файл, сколько вариантов). Имена: `…_01.ogg` → `…_02.ogg`, `…_03.ogg`;
# у файлов без номера варианты получают номер с `_02` (исходный файл не переименовывается).
VARIANT_SETS = [
    # детали атмосферы — по 2 новых
    ("hive.detail_creak", "hive/detail_creak_01.ogg", 2),
    ("hive.detail_bubbles", "hive/detail_bubbles_01.ogg", 2),
    ("hive.detail_membrane", "hive/detail_membrane_01.ogg", 2),
    ("hive.detail_scuttle", "hive/detail_scuttle_01.ogg", 2),
    # всплеск кислоты +3
    ("acid_splash", "entity/acid_splash.ogg", 3),
    # сердцебиение блока +2, скрип органики +2
    ("heartbeat_loop", "block/heartbeat_loop.ogg", 2),
    ("organic_creak", "entity/organic_creak.ogg", 2),
    # переваривание +1, сердце Улья +1, крик глаза +1, тревога +1
    ("digestor_churn", "block/digestor_churn.ogg", 1),
    ("hive.heartbeat", "block/hive_heartbeat.ogg", 1),
    ("hive.eye_screech", "block/hive_eye_screech.ogg", 1),
    ("hive.alarm", "block/hive_alarm.ogg", 1),
    # лопание пустулы +2, синапс +2, разрыв крипера +1
    ("pustule_burst", "block/pustule_burst.ogg", 2),
    ("block.synapse_node.pulse", "block/synapse_node_pulse_01.ogg", 2),
    ("creeper_rupture", "block/creeper_rupture.ogg", 1),
    # отскок от кости +2, косы +2 (по одному удару на косу), граната и щит +2
    ("bone_deflect", "block/bone_deflect.ogg", 2),
    ("item.bone_scythe.hit", "combat/bone_scythe_hit_01.ogg", 1),
    ("item.ossified_scythe.hit", "combat/ossified_scythe_hit_01.ogg", 1),
    ("entity.pustule_grenade.impact", "entity/pustule_grenade_impact_01.ogg", 1),
    ("entity.sinew_shield.block", "entity/sinew_shield_block_01.ogg", 1),
]

# Голоса Пакета 2 (HiveVoices.java): существо → роли. Варианты — только хурт и смерть.
P2_VOICES = {
    "cave_spider": ("ambient", "hurt", "death"),
    "silverfish": ("ambient", "hurt", "death"),
    "endermite": ("ambient", "hurt", "death"),
    "magma_cube": ("hurt", "death"),
    "vex": ("ambient", "hurt", "death"),
    "warden": ("ambient", "hurt", "death"),
    "husk": ("ambient", "attack", "hurt", "death"),
    "creaking": ("ambient", "hurt", "death"),
    "phantom": ("hurt", "death"),
    "stray": ("ambient", "hurt", "death"),
}
VOICE_VARIANT_ROLES = ("hurt", "death")
VOICE_VARIANTS = 2

# Голоса Пакета 1 (Wave2Sounds.java): 7 существ × 4 роли. Вариантов не получают —
# только вариацию высоты, как голоса Пакета 2 (см. «Известное ограничение» §5 плана).
WAVE2_MOBS = ("enderman", "slime", "vindicator", "pillager", "witch", "evoker", "ravager")
WAVE2_ROLES = ("ambient", "attack", "hurt", "death")

# Параметры, которые вариант передаёт рецепту дополнительно к параметрам исходника.
# Сухожильный щит — почти детерминированный рецепт (низкая струна и глухой удар без шума):
# с другим зерном получается копия (ncc 0,90). Вариант берёт другую высоту струны —
# 158 Гц против 183,8 Гц у исходного файла (обе внутри диапазона рецепта 150–185 Гц).
VARIANT_OVERRIDES = {
    "entity/sinew_shield_block_02.ogg": {"f0": 158.0},
}

_NUM = re.compile(r"^(?P<stem>.+?)_(?P<n>\d{2})\.ogg$")


def variant_names(src, count):
    m = _NUM.match(src)
    stem = m.group("stem") if m else src[:-4]
    start = int(m.group("n")) + 1 if m else 2
    return ["%s_%02d.ogg" % (stem, n) for n in range(start, start + count)]


def variant_rows():
    """[(событие, исходный файл, новый файл)] — 70 строк."""
    rows = []
    for ev, src, count in VARIANT_SETS:
        for new in variant_names(src, count):
            rows.append((ev, src, new))
    for mob, roles in P2_VOICES.items():
        for role in roles:
            if role in VOICE_VARIANT_ROLES:
                src = "entity/infected_%s_%s_01.ogg" % (mob, role)
                for new in variant_names(src, VOICE_VARIANTS):
                    rows.append(("entity.infected_%s.%s" % (mob, role), src, new))
    return rows


def variants_by_event():
    """{событие: {исходный файл: [новые файлы]}}"""
    out = {}
    for ev, src, new in variant_rows():
        out.setdefault(ev, {}).setdefault(src, []).append(new)
    return out


def p2_voice_events():
    return ["entity.infected_%s.%s" % (mob, role) for mob, roles in P2_VOICES.items() for role in roles]


def wave2_voice_events():
    return ["entity.infected_%s.%s" % (mob, role) for mob in WAVE2_MOBS for role in WAVE2_ROLES]
