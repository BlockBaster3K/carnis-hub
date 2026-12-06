# -*- coding: utf-8 -*-
"""Пакет 7 «Дальнее»: пять новых файлов банка (CARNIS_Sound_Plan.md §8).

  * два слоя охоты `hive/hunt_pulse_01.ogg` и `hive/hunt_pulse_02.ogg` — один рецепт `hunt_pulse`
    (`recipes_p7.py`), бесшовная петля 8 с. Зерно генератора выводится из имени файла
    (`core.rng_for`), поэтому у двух файлов одна сетка пульса и разная фактура;
  * три недостающих материала блоков: мокрый разрыв ткани, постановка окостеневшего блока,
    шаг по плотной ткани.

Таблица — единственный источник и для сборки банка (`manifest.py`), и для поставки
(`transfer/4110_p7/scripts/p7_plan.py`).
"""

# Новые файлы: событие, файл, рецепт, параметры рецепта, обёртка «улейным» характером, паспорт и материал.
#   duration_s  — длительность файла, с;
#   lufs_m_max  — целевая громкость LUFS-M (паспорт файла);
#   peak_dbfs   — потолок пика (дБFS); build.py держит пик ниже потолка с запасом на кодек;
#   wrap        — пресет `hive.character` (как у соседних файлов того же материала).
NEW_FILES = (
    dict(event="hive.hunt_pulse", rel="hive/hunt_pulse_01.ogg", recipe="hunt_pulse", kw={"loop": 2.0}, wrap=None,
         duration_s=8.0, lufs_m_max=-20.0, peak_dbfs=-3.0,
         material="block/heartbeat_loop.ogg, hive/amb_core.ogg",
         what="слой охоты: низкий пульс 3+3+2, гул малой секунды, бесшовная петля"),
    dict(event="hive.hunt_pulse", rel="hive/hunt_pulse_02.ogg", recipe="hunt_pulse", kw={"loop": 2.0}, wrap=None,
         duration_s=8.0, lufs_m_max=-20.0, peak_dbfs=-3.0,
         material="block/heartbeat_loop.ogg, hive/amb_core.ogg",
         what="второй дубль слоя охоты: та же сетка пульса, другая фактура"),
    dict(event="block.flesh_wet.break", rel="block/hive_block_break_04_wet.ogg", recipe="block_break_wet", kw={},
         wrap="block", duration_s=0.70, lufs_m_max=-18.0, peak_dbfs=-4.5,
         material="block/hive_block_break_01_tear.ogg",
         what="мокрый разрыв ткани: разрыв + «чваки» + капли"),
    dict(event="block.flesh_crunch.place", rel="block/hive_block_place_04_crunch.ogg", recipe="block_place_crunch",
         kw={}, wrap="block", duration_s=0.32, lufs_m_max=-22.5, peak_dbfs=-6.0,
         material="block/hive_block_place_02_dense.ogg, block/hive_block_break_03_crunch.ogg",
         what="постановка окостеневшего блока: костяной стук и треск"),
    dict(event="block.flesh_dense.step", rel="flesh/flesh_block_step_04.ogg", recipe="flesh_step_dense", kw={},
         wrap="flesh", duration_s=0.36, lufs_m_max=-19.5, peak_dbfs=-5.0,
         material="flesh/flesh_block_step_01.ogg",
         what="шаг по плотной ткани: тяжёлый низ, без отрыва"),
)


def new_rows():
    """[(событие, новый файл, материал)] — новые файлы Пакета 7."""
    return [(f["event"], f["rel"], f["material"]) for f in NEW_FILES]


def targets():
    """{файл: паспорт} — длительность, целевая LUFS-M и потолок пика новых файлов."""
    return {f["rel"]: dict(duration_s=f["duration_s"], lufs_m_max=f["lufs_m_max"], peak_dbfs=f["peak_dbfs"])
            for f in NEW_FILES}


def p7_files():
    """Все файлы Пакета 7 в отсортированном порядке."""
    return sorted(f["rel"] for f in NEW_FILES)
