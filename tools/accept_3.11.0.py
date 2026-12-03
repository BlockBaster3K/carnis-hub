#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Приёмка пакета 3.11.0 — MAJOR-очередь: жилы, верхняя грань, Curios legs+feet, горение.

Что проверяется дополнительно к базовому гейту 3.8.0 (подмена версии) и
§4a/§4b/§4c/§4d/§4e (импортируются из accept_3.10.0, чтобы не разошлись):

    1б. Своя дельта к 3.10.1. Точно 22 изменённых файла, 8 добавленных,
        0 удалённых. Список — ниже, файл-в-файл; это подпись того, что
        3.11.0 не тащит за собой ничего лишнего.

Использование:
    python3 tools/accept_3.11.0.py [путь_к_zip] [путь_к_манифесту]

Коды: 0 — ПРИНЯТО, 1 — ЕСТЬ РАСХОЖДЕНИЯ, 2 — ошибка запуска.
"""
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

VERSION = "3.11.0"

# Дельта 3.11.0 считается от ПРИНЯТОГО 3.10.1, а не от 3.10.0.
DELTA_PREV_3110 = os.path.join(REPO, "01-coder", "3.10.1",
                               "project-3.10.1-clean.zip")

# Ровно 22 изменённых файла 3.11.0 против 3.10.1 (сверено скриптом 2026-11-28):
#   4 версии мода (gradle.properties, mods.toml, README, MANIFEST);
#   6 java: горение живой/окремневшей плоти (FleshBlock), появление жил
#     (FleshVeinsBlock: не на плоти + куб 3×3×3), верхняя грань тела улья
#     (HiveBody), тинт тиров (ClientModEvents), любопытные слоты в проверках
#     сета (NeuroArmorEventHandler, FleshboundArmorItem);
#   12 моделей граней жил (tintindex для тинта по тиру).
DELTA_ALLOW_3110 = (
    # версия
    "README.md",
    "gradle.properties",
    "MANIFEST.txt",
    "src/main/resources/META-INF/mods.toml",
    # код
    "src/main/java/com/carnis/mod/block/FleshBlock.java",
    "src/main/java/com/carnis/mod/block/FleshVeinsBlock.java",
    "src/main/java/com/carnis/mod/block/HiveBody.java",
    "src/main/java/com/carnis/mod/client/ClientModEvents.java",
    "src/main/java/com/carnis/mod/event/NeuroArmorEventHandler.java",
    "src/main/java/com/carnis/mod/item/armor/FleshboundArmorItem.java",
    # модели граней жил: tintindex по тиру (временный тинт, решение заказчика)
    "src/main/resources/assets/carnis/models/block/flesh_veins_t1_1_face.json",
    "src/main/resources/assets/carnis/models/block/flesh_veins_t1_2_face.json",
    "src/main/resources/assets/carnis/models/block/flesh_veins_t1_face.json",
    "src/main/resources/assets/carnis/models/block/flesh_veins_t2_1_face.json",
    "src/main/resources/assets/carnis/models/block/flesh_veins_t2_2_face.json",
    "src/main/resources/assets/carnis/models/block/flesh_veins_t2_face.json",
    "src/main/resources/assets/carnis/models/block/flesh_veins_t3_1_face.json",
    "src/main/resources/assets/carnis/models/block/flesh_veins_t3_2_face.json",
    "src/main/resources/assets/carnis/models/block/flesh_veins_t3_face.json",
    "src/main/resources/assets/carnis/models/block/flesh_veins_t4_1_face.json",
    "src/main/resources/assets/carnis/models/block/flesh_veins_t4_2_face.json",
    "src/main/resources/assets/carnis/models/block/flesh_veins_t4_face.json",
)

# Ровно 8 новых файлов 3.11.0 (сверено скриптом 2026-11-28):
DELTA_ALLOW_3110_ADDED = (
    # curios-bridge: изоляция типов Curios для необязательной зависимости
    "src/main/java/com/carnis/mod/compat/CuriosBridge.java",
    "src/main/java/com/carnis/mod/compat/CuriosSupport.java",
    "src/main/java/com/carnis/mod/compat/WornPieces.java",
    # отмена «замурованному» урону внутри тела улья
    "src/main/java/com/carnis/mod/event/HivePhasingDamageHandler.java",
    # слоты legs/feet: датапак мода (namespace carnis)
    "src/main/resources/data/carnis/curios/slots/legs.json",
    "src/main/resources/data/carnis/curios/slots/feet.json",
    # теги предметов для этих слотов (namespace curios)
    "src/main/resources/data/curios/tags/items/legs.json",
    "src/main/resources/data/curios/tags/items/feet.json",
)


def check_delta_3110(pkg_path):
    """Дельта 3.11.0 к ПРИНЯТОМУ 3.10.1. Точные множества: 22 изменённых,
    8 добавленных, 0 удалённых."""
    import hashlib
    import zipfile as _zip

    print()
    print("1б) Дельта к принятому 3.10.1 — ровно 22 изменённых и 8 добавленных файла")
    if not os.path.isfile(DELTA_PREV_3110):
        print("  x эталона 3.10.1 нет — сверять не с чем")
        return ["дельта 3.11.0: пакета-эталона нет"]

    def files_of(zpath):
        with _zip.ZipFile(zpath) as z:
            return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}

    try:
        cur = files_of(pkg_path)
        prev = files_of(DELTA_PREV_3110)
    except (OSError, _zip.BadZipFile) as e:
        print("  x не читается: %s" % e)
        return ["дельта 3.11.0: пакет не читается"]

    def sha(b):
        return hashlib.sha256(b).hexdigest()

    added = sorted(set(cur) - set(prev))
    removed = sorted(set(prev) - set(cur))
    changed = sorted(f for f in cur if f in prev and sha(cur[f]) != sha(prev[f]))

    print("  добавлено %d, изменено %d, удалено %d" % (len(added), len(changed), len(removed)))
    problems = []
    extra_added = sorted(set(added) - set(DELTA_ALLOW_3110_ADDED))
    missing_added = sorted(set(DELTA_ALLOW_3110_ADDED) - set(added))
    for p in extra_added:
        print("    + неожиданный новый файл: %s" % p)
    for p in missing_added:
        print("    ~ отсутствует ожидаемо новый файл: %s" % p)
    if extra_added:
        problems.append("дельта: добавлены неожиданные файлы: %s" % ", ".join(extra_added[:5]))
    if missing_added:
        problems.append("дельта: не добавлены ожидаемые файлы: %s" % ", ".join(missing_added[:5]))
    if removed:
        for p in removed:
            print("    - %s" % p)
        problems.append("дельта: пропали файлы: %s" % ", ".join(removed[:5]))
    expected = set(DELTA_ALLOW_3110)
    missing = sorted(expected - set(changed))
    unexpected = sorted(set(changed) - expected)
    for p in missing:
        print("    ~ отсутствует ожидаемое изменение: %s" % p)
    for p in unexpected:
        print("    ~ неожиданное изменение: %s" % p)
    if missing:
        problems.append("дельта: не применены правки: %s" % ", ".join(missing[:5]))
    if unexpected:
        problems.append("дельта: изменены необъявленные файлы: %s" % ", ".join(unexpected[:5]))
    if not problems:
        print("  v дельта 3.11.0 к 3.10.1: 22 изменённых и 8 добавленных — как и запланировано")
    return problems


def main():
    args = sys.argv[1:]
    pkg = args[0] if args else os.path.join(
        REPO, "01-coder", VERSION, "project-%s-clean.zip" % VERSION)
    if not os.path.exists(pkg):
        print("НЕТ ПАКЕТА: %s" % pkg)
        print("Код 2 — ошибка запуска, а не приговор пакету.")
        return 2

    print("=" * 78)
    print("Приёмка пакета %s — MAJOR-очередь: жилы, верхняя грань, Curios legs+feet" % VERSION)
    print("=" * 78)

    # 1. Базовый гейт 3.8.0 с подменённой версией (все его проверки).
    base = os.path.join(REPO, "tools", "accept_3.8.0.py")
    if not os.path.isfile(base):
        print("НЕТ ГЕЙТА 3.8.0: %s" % base)
        print("Код 2 — ошибка запуска.")
        return 2
    import importlib.util
    spec = importlib.util.spec_from_file_location("accept_380_for_3110", base)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.VERSION = VERSION
    # Ожидаемый рост — объединение 3.8.0+3.8.1+3.10.0 + датапак слотов 3.11.0:
    # всё остальное 3.11.0 покрывается префиксами либо java/.
    spec3100 = importlib.util.spec_from_file_location(
        "accept_3100", os.path.join(REPO, "tools", "accept_3.10.0.py"))
    a3100 = importlib.util.module_from_spec(spec3100)
    spec3100.loader.exec_module(a3100)
    GROWN_3110 = ("src/main/resources/data/carnis/curios/",)
    grown = tuple(dict.fromkeys(tuple(mod.GROWN_380) + a3100.GROWN_381 + a3100.GROWN_310
                                + GROWN_3110))
    mod.GROWN_380 = grown

    print()
    print("Правила: гейт 3.8.0, версия подменена на %s, ожидаемый рост — %d путей"
          % (VERSION, len(grown)))
    print()
    _argv_restore = list(sys.argv)
    sys.argv = [sys.argv[0], pkg]
    try:
        base_rc = mod.main()
    finally:
        sys.argv = _argv_restore
    print()
    print("=" * 78)
    print("Итог правил 3.8.0: код %d" % base_rc)

    # 2. Блоки §4 из 3.10.0 (импортируем, чтобы не разошлись с 3.10.0).
    extra = []
    extra += check_delta_3110(pkg)
    extra += a3100.check_require_anims(pkg)
    extra += a3100.check_volume_semantics(pkg)
    extra += a3100.check_core9(pkg)
    extra += a3100.check_java_refs(pkg)
    extra += a3100.check_variant_sets(pkg)

    print()
    print("=" * 78)
    if base_rc == 0 and not extra:
        print("ИТОГ: ПРИНЯТО — правила 3.8.0, S4-блоки и дельта 3.11.0 пройдены.")
        return 0
    if base_rc != 0 and extra:
        print("ИТОГ: ЕСТЬ РАСХОЖДЕНИЯ — правила 3.8.0 (код %d) и %d новых блока"
              % (base_rc, len(extra)))
        for e in extra:
            print("  · %s" % e)
        return 1
    if base_rc != 0:
        print("ИТОГ: ЕСТЬ РАСХОЖДЕНИЯ — правила 3.8.0 дали код %d" % base_rc)
        return 1
    print("ИТОГ: ЕСТЬ РАСХОЖДЕНИЯ — правила 3.8.0 пройдены, но блоки 3.11.0 нет: %d"
          % len(extra))
    for e in extra:
        print("  · %s" % e)
    return 1


if __name__ == "__main__":
    sys.exit(main())
