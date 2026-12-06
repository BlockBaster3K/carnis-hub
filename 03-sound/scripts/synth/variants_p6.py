# -*- coding: utf-8 -*-
"""Пакет 6 «Игрок»: восемь новых файлов банка (CARNIS_Sound_Plan.md §7).

  * шесть новых файлов — три новых рецепта (`recipes_p6.py`): сердцебиение игрока, три стингера
    стадий заражения, два дубля «спорового облака»;
  * два варианта существующего файла шёпота — тот же рецепт с другим зерном (`core.rng_for`
    выводит зерно из имени файла), паспорт варианта равен паспорту исходника.

Таблица — единственный источник и для сборки банка (`manifest.py`), и для поставки
(`transfer/4110_p6/scripts/p6_plan.py`).
"""
try:  # как пакет (`synth.manifest`) и как верхнеуровневый модуль (скрипты поставки)
    from .variants_p5 import variant_names
except ImportError:
    from variants_p5 import variant_names

# Новые файлы: событие, файл, рецепт, параметры рецепта, паспорт и материал, из которого сделан звук.
#   duration_s  — длительность файла, с;
#   lufs_m_max  — целевая громкость LUFS-M (паспорт файла);
#   peak_dbfs   — потолок пика (дБFS); build.py держит пик ниже потолка с запасом на кодек.
NEW_FILES = (
    dict(event="player_heartbeat", rel="hallucination/player_heartbeat.ogg", recipe="player_heartbeat", kw={},
         duration_s=0.62, lufs_m_max=-16.0, peak_dbfs=-2.0,
         material="block/heartbeat_loop.ogg", what="сердцебиение игрока: один цикл «луб-дуб», сухой и близкий"),
    dict(event="infection_stage_1", rel="hallucination/infection_stage_1.ogg", recipe="stage_stinger",
         kw={"kind": "release"}, duration_s=0.90, lufs_m_max=-22.0, peak_dbfs=-3.0,
         material="hive/zone_stinger_release.ogg", what="стадия 1: спадающий кластер и выдох"),
    dict(event="infection_stage_2", rel="hallucination/infection_stage_2.ogg", recipe="stage_stinger",
         kw={"kind": "deep"}, duration_s=1.10, lufs_m_max=-19.5, peak_dbfs=-3.0,
         material="hive/zone_stinger_deep.ogg", what="стадия 2: нисходящий кластер, удар в глубине"),
    dict(event="infection_stage_3", rel="hallucination/infection_stage_3.ogg", recipe="stage_stinger",
         kw={"kind": "intensify"}, duration_s=1.30, lufs_m_max=-17.0, peak_dbfs=-3.0,
         material="hive/zone_stinger_intensify.ogg", what="стадия 3: восходящий диссонанс, ускоряющийся треск"),
    dict(event="spore_puff", rel="entity/spore_puff_01.ogg", recipe="spore_puff", kw={},
         duration_s=0.50, lufs_m_max=-20.0, peak_dbfs=-3.0,
         material="block/pustule_burst.ogg, entity/acid_splash.ogg", what="споры выходят наружу: мягкий «пфф»"),
    dict(event="spore_puff", rel="entity/spore_puff_02.ogg", recipe="spore_puff", kw={},
         duration_s=0.50, lufs_m_max=-20.0, peak_dbfs=-3.0,
         material="block/pustule_burst.ogg, entity/acid_splash.ogg", what="второй дубль «пфф»"),
)

# Варианты существующих файлов: (событие, исходный файл, сколько вариантов).
# Имена — как в Пакете 5: `…_02.ogg`, `…_03.ogg`.
VARIANT_SETS = (
    ("phantom_whisper", "hallucination/phantom_whisper.ogg", 2),
)


def variant_rows():
    """[(событие, исходный файл, новый файл)] — варианты Пакета 6."""
    rows = []
    for ev, src, count in VARIANT_SETS:
        for new in variant_names(src, count):
            rows.append((ev, src, new))
    return rows


def new_rows():
    """[(событие, новый файл, материал)] — новые файлы Пакета 6."""
    return [(f["event"], f["rel"], f["material"]) for f in NEW_FILES]


def all_rows():
    """[(событие, исходный файл или материал, новый файл)] — все восемь файлов Пакета 6."""
    return [(ev, src, new) for ev, src, new in variant_rows()] + list(new_rows())


def targets():
    """{файл: паспорт} — длительность, целевая LUFS-M и потолок пика новых файлов."""
    return {f["rel"]: dict(duration_s=f["duration_s"], lufs_m_max=f["lufs_m_max"], peak_dbfs=f["peak_dbfs"])
            for f in NEW_FILES}


def p6_files():
    """Все файлы Пакета 6 (новые и варианты) в отсортированном порядке."""
    return sorted([f["rel"] for f in NEW_FILES] + [new for _ev, _src, new in variant_rows()])
