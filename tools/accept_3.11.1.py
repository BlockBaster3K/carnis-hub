#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Приёмка пакета 3.11.1 — PATCH-очередь: четыре бага из обратной связи заказчика.

Что проверяется дополнительно к базовому гейту 3.8.0 (подмена версии) и
§4a/§4b/§4c/§4d/§4e (импортируем из accept_3.10.0, как 3.11.0):

    1б. Своя дельта к 3.11.0. Точно 11 изменённых файлов, 3 добавленных,
        0 удалённых. Список — ниже, файл-в-файл.

Базовые ожидания версии/роста/§4 наследуются от 3.11.0 без изменений;
дельта считается от ПРИНЯТОГО 3.11.0, а не от 3.10.1.

Использование:
    python3 tools/accept_3.11.1.py [путь_к_zip] [путь_к_манифесту]

Коды: 0 — ПРИНЯТО, 1 — ЕСТЬ РАСХОЖДЕНИЯ, 2 — ошибка запуска.
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

VERSION = "3.11.1"

# Дельта 3.11.1 считается от ПРИНЯТОГО 3.11.0.
DELTA_PREV_3111 = os.path.join(REPO, "01-coder", "3.11.0",
                               "project-3.11.0-clean.zip")

# Ровно 11 изменённых файлов 3.11.1 против 3.11.0 (сверено скриптом 2026-11-28):
#   4 версии мода (gradle.properties, mods.toml, README, MANIFEST);
#   2 lang-файла (Curios: curios.identifier.legs/feet);
#   5 java: куб 3×3×3 жил только для опоры-плоти (FleshVeinsBlock),
#     снап на верхнюю поверхность вместо TOP_SLAB-коллизии (HiveBody +
#     HivePhaseLandingHandler — новый), флора плоти требует зазора
#     3×3×3 (FleshBlock + NeuralMossBlock).
DELTA_ALLOW_3111 = (
    # версия
    "README.md",
    "gradle.properties",
    "MANIFEST.txt",
    "src/main/resources/META-INF/mods.toml",
    # lang: подписи слотов legs/feet для Curios
    "src/generated/resources/assets/carnis/lang/en_us.json",
    "src/generated/resources/assets/carnis/lang/ru_ru.json",
    # код
    "src/main/java/com/carnis/mod/block/FleshBlock.java",
    "src/main/java/com/carnis/mod/block/FleshVeinsBlock.java",
    "src/main/java/com/carnis/mod/block/HiveBody.java",
    "src/main/java/com/carnis/mod/block/NeuralMossBlock.java",
    "src/main/java/com/carnis/mod/event/HivePhasingDamageHandler.java",
)

# Ровно 3 новых файла 3.11.1 (сверено скриптом 2026-11-28):
DELTA_ALLOW_3111_ADDED = (
    # зазор между блоками флоры плоти (куб 3×3×3, как у жил)
    "src/main/java/com/carnis/mod/block/FloraSpacing.java",
    # посадка падающей сущности на верхнюю грань тела улья
    "src/main/java/com/carnis/mod/event/HivePhaseLandingHandler.java",
    # выдача слотов Curios игроку (head/legs/feet) — без этого слоты не видны
    "src/main/resources/data/carnis/curios/entities/player.json",
)


def check_delta_3111(pkg_path):
    """Дельта 3.11.1 к ПРИНЯТОМУ 3.11.0. Точные множества: 11 изменённых,
    3 добавленных, 0 удалённых."""
    import hashlib
    import zipfile as _zip

    print()
    print("1б) Дельта к принятому 3.11.0 — ровно 11 изменённых и 3 добавленных файла")
    if not os.path.isfile(DELTA_PREV_3111):
        print("  x эталона 3.11.0 нет — сверять не с чем")
        return ["дельта 3.11.1: пакета-эталона нет"]

    def files_of(zpath):
        with _zip.ZipFile(zpath) as z:
            return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}

    try:
        cur = files_of(pkg_path)
        prev = files_of(DELTA_PREV_3111)
    except (OSError, _zip.BadZipFile) as e:
        print("  x не читается: %s" % e)
        return ["дельта 3.11.1: пакет не читается"]

    def sha(b):
        return hashlib.sha256(b).hexdigest()

    added = sorted(set(cur) - set(prev))
    removed = sorted(set(prev) - set(cur))
    changed = sorted(f for f in cur if f in prev and sha(cur[f]) != sha(prev[f]))

    print("  добавлено %d, изменено %d, удалено %d" % (len(added), len(changed), len(removed)))
    problems = []
    extra_added = sorted(set(added) - set(DELTA_ALLOW_3111_ADDED))
    missing_added = sorted(set(DELTA_ALLOW_3111_ADDED) - set(added))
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
    expected = set(DELTA_ALLOW_3111)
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
        print("  v дельта 3.11.1 к 3.11.0: 11 изменённых и 3 добавленных — как и запланировано")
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
    print("Приёмка пакета %s — PATCH-очередь: четыре бага заказчика" % VERSION)
    print("=" * 78)

    # 1. Базовый гейт 3.8.0 с подменённой версией (все его проверки).
    base = os.path.join(REPO, "tools", "accept_3.8.0.py")
    if not os.path.isfile(base):
        print("НЕТ ГЕЙТА 3.8.0: %s" % base)
        print("Код 2 — ошибка запуска.")
        return 2
    import importlib.util
    spec = importlib.util.spec_from_file_location("accept_380_for_3111", base)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.VERSION = VERSION
    # Ожидаемый рост — объединение 3.8.0+3.8.1+3.10.0 + датапак-слотов 3.11.0
    # + датапак-игрок 3.11.1: всё остальное 3.11.x покрывается префиксами
    # либо java/.
    spec3100 = importlib.util.spec_from_file_location(
        "accept_3100", os.path.join(REPO, "tools", "accept_3.10.0.py"))
    a3100 = importlib.util.module_from_spec(spec3100)
    spec3100.loader.exec_module(a3100)
    GROWN_3111 = ("src/main/resources/data/carnis/curios/",)
    grown = tuple(dict.fromkeys(tuple(mod.GROWN_380) + a3100.GROWN_381 + a3100.GROWN_310
                                + GROWN_3111))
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
    extra += check_delta_3111(pkg)
    extra += a3100.check_require_anims(pkg)
    extra += a3100.check_volume_semantics(pkg)
    extra += a3100.check_core9(pkg)
    extra += a3100.check_java_refs(pkg)
    extra += a3100.check_variant_sets(pkg)

    print()
    print("=" * 78)
    if base_rc == 0 and not extra:
        print("ИТОГ: ПРИНЯТО — правила 3.8.0, S4-блоки и дельта 3.11.1 пройдены.")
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
    print("ИТОГ: ЕСТЬ РАСХОЖДЕНИЯ — правила 3.8.0 пройдены, но блоки 3.11.1 нет: %d"
          % len(extra))
    for e in extra:
        print("  · %s" % e)
    return 1


if __name__ == "__main__":
    sys.exit(main())
