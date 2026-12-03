#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Приёмка пакета 3.10.1 — хотфикс дефектов playtest 3.10.0.

Зачем отдельный файл. 3.10.0 оказалось в игре сломанным четырьмя способами
(ноги/жало паука, variant B == старая модель, скорость всех четырёх
инфицированных, flesh_veins не из присланного архива). 3.10.1 — ИСПРАВЛЕНИЕ,
а не новая механика: ничего не добавляется, ничего не удаляется, 40 ресурсов
и 3 файла состояния версии меняются точечно. Дельта к ПРИНЯТОМУ 3.10.0
поэтому жёстче, чем у обычной сдачи: любые файлы вне списка из 43 — провал.

Что проверяется дополнительно к базовому гейту 3.8.0 (подмена версии) и
§4a/§4b/§4c/§4d/§4e (импортируются из accept_3.10.0, чтобы не разошлись):

    1б. Своя дельта к 3.10.0. Точно 43 изменённых файла, 0 добавленных,
        0 удалённых. Список — ниже, файл-в-файл; это подпись того, что
        3.10.1 не тащит за собой ничего лишнего.

Использование:
    python3 tools/accept_3.10.1.py [путь_к_zip] [путь_к_манифесту]

Коды: 0 — ПРИНЯТО, 1 — ЕСТЬ РАСХОЖДЕНИЯ, 2 — ошибка запуска.
"""
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

VERSION = "3.10.1"

# Дельта 3.10.1 считается от ПРИНЯТОГО 3.10.0, а не от 3.9.0.
DELTA_PREV_3101 = os.path.join(REPO, "01-coder", "3.10.0",
                               "project-3.10.0-clean.zip")

# Ровно 43 файла 3.10.1 против 3.10.0 (сверено скриптом 2026-11-28):
#   4 версии мода (gradle.properties, mods.toml, README, MANIFEST);
#   5 java: базовые скорости четырёх мобов + VariantAttributes (множители);
#   9 анимаций/геометрий: A-наборы четырёх мобов + infected_spider_b
#     (дуга жала в отдыхе/во всех клипах + ось Z для лап);
#   20 текстур: A/B свитки художника (image-7), glowmask по правилу Р-3,
#     α → бинарная; 12 flesh_veins — присланный cutout-архив;
DELTA_ALLOW_3101 = (
    # версия
    "README.md",
    "gradle.properties",
    "MANIFEST.txt",
    "src/main/resources/META-INF/mods.toml",
    # код: скорость (4 моба) + бонусы вариантов
    "src/main/java/com/carnis/mod/entity/InfectedCreeperEntity.java",
    "src/main/java/com/carnis/mod/entity/InfectedSkeletonEntity.java",
    "src/main/java/com/carnis/mod/entity/InfectedSpiderEntity.java",
    "src/main/java/com/carnis/mod/entity/InfectedZombieEntity.java",
    "src/main/java/com/carnis/mod/entity/VariantAttributes.java",
    # анимации: A-наборы переписаны, B-спайдер — дуга жала + ось Z
    "src/main/resources/assets/carnis/animations/entity/infected_creeper.animation.json",
    "src/main/resources/assets/carnis/animations/entity/infected_skeleton.animation.json",
    "src/main/resources/assets/carnis/animations/entity/infected_spider.animation.json",
    "src/main/resources/assets/carnis/animations/entity/infected_spider_b.animation.json",
    "src/main/resources/assets/carnis/animations/entity/infected_zombie.animation.json",
    # геометрия A (художник, image-7)
    "src/main/resources/assets/carnis/geo/entity/infected_creeper.geo.json",
    "src/main/resources/assets/carnis/geo/entity/infected_skeleton.geo.json",
    "src/main/resources/assets/carnis/geo/entity/infected_spider.geo.json",
    "src/main/resources/assets/carnis/geo/entity/infected_zombie.geo.json",
    # flesh_veins: присланный cutout (99-incoming/flesh_veins_cutout_seamless.zip)
    "src/main/resources/assets/carnis/textures/block/flesh_veins_t1.png",
    "src/main/resources/assets/carnis/textures/block/flesh_veins_t1_1.png",
    "src/main/resources/assets/carnis/textures/block/flesh_veins_t1_2.png",
    "src/main/resources/assets/carnis/textures/block/flesh_veins_t2.png",
    "src/main/resources/assets/carnis/textures/block/flesh_veins_t2_1.png",
    "src/main/resources/assets/carnis/textures/block/flesh_veins_t2_2.png",
    "src/main/resources/assets/carnis/textures/block/flesh_veins_t3.png",
    "src/main/resources/assets/carnis/textures/block/flesh_veins_t3_1.png",
    "src/main/resources/assets/carnis/textures/block/flesh_veins_t3_2.png",
    "src/main/resources/assets/carnis/textures/block/flesh_veins_t4.png",
    "src/main/resources/assets/carnis/textures/block/flesh_veins_t4_1.png",
    "src/main/resources/assets/carnis/textures/block/flesh_veins_t4_2.png",
    # текстуры/glowmask 8 мобов (художник image-7; маска (255,92,57), α∈{0,255})
    "src/main/resources/assets/carnis/textures/entity/infected_creeper.png",
    "src/main/resources/assets/carnis/textures/entity/infected_creeper_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton.png",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton_b.png",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton_b_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_skeleton_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_spider.png",
    "src/main/resources/assets/carnis/textures/entity/infected_spider_b_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_spider_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie.png",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie_b.png",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie_b_glowmask.png",
    "src/main/resources/assets/carnis/textures/entity/infected_zombie_glowmask.png",
)


def check_delta_3101(pkg_path):
    """Дельта 3.10.1 к ПРИНЯТОМУ 3.10.0. Точное множество из 43 файлов.

    Здесь не «префиксы», а точное равенство множеств: 3.10.1 ничего не
    добавляет и ничего не удаляет, поэтому любое расхождение — сигнал,
    что в пакет уехало не то.
    """
    import hashlib
    import zipfile as _zip

    print()
    print("1б) Дельта к принятому 3.10.0 — ровно ожидаемые 43 файла")
    if not os.path.isfile(DELTA_PREV_3101):
        print("  x эталона 3.10.0 нет — сверять не с чем")
        return ["дельта 3.10.1: пакета-эталона нет"]

    def files_of(zpath):
        with _zip.ZipFile(zpath) as z:
            return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}

    try:
        cur = files_of(pkg_path)
        prev = files_of(DELTA_PREV_3101)
    except (OSError, _zip.BadZipFile) as e:
        print("  x не читается: %s" % e)
        return ["дельта 3.10.1: пакет не читается"]

    def sha(b):
        return hashlib.sha256(b).hexdigest()

    added = sorted(set(cur) - set(prev))
    removed = sorted(set(prev) - set(cur))
    changed = sorted(f for f in cur if f in prev and sha(cur[f]) != sha(prev[f]))

    print("  добавлено %d, изменено %d, удалено %d" % (len(added), len(changed), len(removed)))
    problems = []
    if added:
        for p in added:
            print("    + %s" % p)
        problems.append("дельта: добавлены неожиданные файлы: %s" % ", ".join(added[:5]))
    if removed:
        for p in removed:
            print("    - %s" % p)
        problems.append("дельта: пропали файлы: %s" % ", ".join(removed[:5]))
    expected = set(DELTA_ALLOW_3101)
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
        print("  v дельта 3.10.1 к 3.10.0: ровно 43 файла, как и запланировано")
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
    print("Приёмка пакета %s — хотфикс дефектов playtest 3.10.0" % VERSION)
    print("=" * 78)

    # 1. Базовый гейт 3.8.0 с подменённой версией (все его проверки).
    base = os.path.join(REPO, "tools", "accept_3.8.0.py")
    if not os.path.isfile(base):
        print("НЕТ ГЕЙТА 3.8.0: %s" % base)
        print("Код 2 — ошибка запуска.")
        return 2
    import importlib.util
    spec = importlib.util.spec_from_file_location("accept_380_for_3101", base)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.VERSION = VERSION
    # Ожидаемый рост — объединение 3.8.0+3.8.1+3.10.0: все фактические
    # изменения 3.10.1 против 3.7.3 уже покрыты префиксами 3.10.0
    # (geo/textures/animations/block/java/manifest/readme), сверено 2026-11-28.
    spec3100 = importlib.util.spec_from_file_location(
        "accept_3100", os.path.join(REPO, "tools", "accept_3.10.0.py"))
    a3100 = importlib.util.module_from_spec(spec3100)
    spec3100.loader.exec_module(a3100)
    grown = tuple(dict.fromkeys(tuple(mod.GROWN_380) + a3100.GROWN_381 + a3100.GROWN_310))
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
    extra += check_delta_3101(pkg)
    extra += a3100.check_require_anims(pkg)
    extra += a3100.check_volume_semantics(pkg)
    extra += a3100.check_core9(pkg)
    extra += a3100.check_java_refs(pkg)
    extra += a3100.check_variant_sets(pkg)

    print()
    print("=" * 78)
    if base_rc == 0 and not extra:
        print("ИТОГ: ПРИНЯТО — правила 3.8.0, S4-блоки и дельта 3.10.1 пройдены.")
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
    print("ИТОГ: ЕСТЬ РАСХОЖДЕНИЯ — правила 3.8.0 пройдены, но блоки 3.10.1 нет: %d"
          % len(extra))
    for e in extra:
        print("  · %s" % e)
    return 1


if __name__ == "__main__":
    sys.exit(main())
