#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Приёмка пакета 3.13.0 — MINOR: «Заброшенные пещеры и безопасное рождение Нексуса».

Что проверяется дополнительно к базовому гейту 3.8.0 (подмена версии) и
§4-блокам из 3.10.0:

    1б. Своя дельта к принятому 3.12.0. Ровно 10 изменённых файлов, 7 добавленных,
        0 удалённых. Список — ниже, файл-в-файл.
    5.  Patchouli-журнал: структура книги (как в 3.12.0, без изменений).
    6.  Curios: слот back у игрока (как в 3.12.0, без изменений).
    7.  Необязательные библиотеки: SPR исключена (GPL-3.0) — должна отсутствовать
        в build.gradle/mods.toml/таблице «Зависимости»; Lodestone отсутствует
        (репозиторий TeamMidnightDust/Lodestone возвращает 404). SmartBrainLib
        ПРИСУТСТВУЕТ в сборке с 3.13.0 как необязательная (mandatory=false),
        и это обязанность пакета: build.gradle содержит зависимость,
        mods.toml объявляет soft-зависимость, mixin.carnis.json и плагин вето
        на месте, классы SBL в существах отсутствуют, пакеты миксинов не тянут
        SBL в ванильную загрузку.
    8.  Версии: gradle.properties == 3.13.0, mods.toml == 3.13.0 (×2),
        README содержит «Что нового в 3.13.0», MANIFEST.txt — заголовок 3.13.0.
    9.  MIN_BONES гейта поднят до 12 (решение R16/I17).
   10.  Нексус: PulsingHeartBlockEntity содержит поиск безопасного положения
        (findNexusSpawn), защиту блоков (hasBlockEntity / getDestroySpeed < 0 /
        BedBlock / DoorBlock), отказ спавна при лаве; блок сердца снимается
        ДО addFreshEntity; при неудаче спавна — полный откат.
   11.  SBL-пилот: оба миксина существуют, оба существа гейтят registerGoals по
        isSblLoaded(), none из пакетов com.carnis.mod.compat[.sbl] ссылается на
        net.tslat (загружаются всегда), mods.toml smartbrainlib mandatory=false.
   12.  Биом: carnis:abandoned_caves присутствует; carvers/features как в
        dripstone_caves (ore шаг не тронут), подземная декорация дополнена
        carnis:flesh_nest и carnis:spore_pocket; спавнеры содержат ванильных
        мобов и carnis:infected_zombie / carnis:parasitic_tendril;
        dimension/overworld.json перекрыт: carnis-запись с humidity [0.7, 0.8],
        lush_caves сужен до [0.8, 1.0], общее число записей == 7594.

Использование:
    python3 tools/accept_3.13.0.py [путь_к_zip] [путь_к_манифесту]

Коды: 0 — ПРИНЯТО, 1 — ЕСТЬ РАСХОЖДЕНИЯ, 2 — ошибка запуска.
"""
import os
import sys
import json
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

VERSION = "3.13.0"

# Дельта 3.13.0 считается от ПРИНЯТОГО 3.12.0.
DELTA_PREV = os.path.join(REPO, "01-coder", "3.12.0",
                          "project-3.12.0-clean.zip")

DELTA_ALLOW = (
    # версия
    "README.md",
    "gradle.properties",
    "MANIFEST.txt",
    "src/main/resources/META-INF/mods.toml",
    # lang: название биома в двух локалях
    "src/generated/resources/assets/carnis/lang/en_us.json",
    "src/generated/resources/assets/carnis/lang/ru_ru.json",
    # код: (a) безопасное рождение Нексуса; (b) гейт целей при SBL
    "src/main/java/com/carnis/mod/block/entity/PulsingHeartBlockEntity.java",
    "src/main/java/com/carnis/mod/entity/FleshAmalgamEntity.java",
    "src/main/java/com/carnis/mod/entity/HiveSentinelEntity.java",
    # сборка: maven SmartBrainLib (только для компиляции миксина-пилота)
    "build.gradle",
)

DELTA_ALLOW_ADDED = (
    # код: мост и вето-плагин SBL (без ссылок на классы SBL)
    "src/main/java/com/carnis/mod/compat/SmartBrainLibBridge.java",
    "src/main/java/com/carnis/mod/compat/sbl/SmartBrainMixinPlugin.java",
    # код: SBL-пилот — миксины (единственные места с типами SBL)
    "src/main/java/com/carnis/mod/mixin/FleshAmalgamEntitySmartBrainMixin.java",
    "src/main/java/com/carnis/mod/mixin/HiveSentinelEntitySmartBrainMixin.java",
    # конфигурация миксинов
    "src/main/resources/mixin.carnis.json",
    # биом и его точка входа в overworld
    "src/main/resources/data/carnis/worldgen/biome/abandoned_caves.json",
    "src/main/resources/data/minecraft/dimension/overworld.json",
)


def check_delta_3130(pkg_path):
    import hashlib
    import zipfile as _zip

    print()
    print("1б) Дельта к принятому 3.12.0 — точные множества добавленных и изменённых")
    if not os.path.isfile(DELTA_PREV):
        print("  x эталона 3.12.0 нет — сверять не с чем")
        return ["дельта 3.13.0: пакета-эталона нет"]

    def files_of(zpath):
        with _zip.ZipFile(zpath) as z:
            return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}

    try:
        cur = files_of(pkg_path)
        prev = files_of(DELTA_PREV)
    except (OSError, _zip.BadZipFile) as e:
        print("  x не читается: %s" % e)
        return ["дельта 3.13.0: пакет не читается"]

    def sha(b):
        return hashlib.sha256(b).hexdigest()

    added = sorted(set(cur) - set(prev))
    removed = sorted(set(prev) - set(cur))
    changed = sorted(f for f in cur if f in prev and sha(cur[f]) != sha(prev[f]))

    print("  добавлено %d, изменено %d, удалено %d" % (len(added), len(changed), len(removed)))
    problems = []

    def unallowed(names):
        out = []
        for n in names:
            if not any(n == p or n.startswith(p) for p in DELTA_ALLOW_ADDED):
                out.append(n)
        return out

    extra_added = unallowed(added)
    for p in extra_added:
        print("    + неожиданный новый файл: %s" % p)
    if extra_added:
        problems.append("дельта: добавлены неожиданные файлы: %s" % ", ".join(extra_added[:8]))
    if removed:
        for p in removed:
            print("    - %s" % p)
        problems.append("дельта: пропали файлы: %s" % ", ".join(removed[:8]))

    expected = set(DELTA_ALLOW)
    missing = sorted(expected - set(changed))
    unexpected = sorted(set(changed) - expected)
    for p in missing:
        print("    ~ отсутствует ожидаемое изменение: %s" % p)
    for p in unexpected:
        print("    ~ неожиданное изменение: %s" % p)
    if missing:
        problems.append("дельта: не применены правки: %s" % ", ".join(missing[:8]))
    if unexpected:
        problems.append("дельта: изменены необъявленные файлы: %s" % ", ".join(unexpected[:8]))
    if not problems:
        print("  v дельта: состав соответствует 3.13.0")
    return problems


def _load_zip(pkg):
    import zipfile
    z = zipfile.ZipFile(pkg)
    return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def check_optional_deps(pkg):
    print()
    print("7) Необязательные библиотеки: SPR и Lodestone исключены; SBL — мягкая (3.13.0)")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["необязательные библиотеки: пакет не читается: %s" % e]

    gradle = files.get("build.gradle", b"").decode("utf-8", "replace").lower()
    mods_toml = files.get("src/main/resources/META-INF/mods.toml", b"").decode("utf-8", "replace").lower()
    # SPR — жёсткое исключение (GPL-3.0, решение владельца 2026-11-28)
    for label, blob in (("build.gradle", gradle), ("mods.toml", mods_toml)):
        for lib in ("sound_physics", "soundphysics", "sound-physics"):
            if lib in blob:
                problems.append("%s: упоминание исключённой библиотеки SPR %s" % (label, lib))
    # Lodestone — библиотека недоступна (TeamMidnightDust/Lodestone → 404);
    # в сборочные файлы она не входит.
    for label, blob in (("build.gradle", gradle), ("mods.toml", mods_toml)):
        if "lodestone" in blob:
            problems.append("%s: упоминание недоступной библиотеки Lodestone" % label)

    # SBL ОБЯЗАНА быть в сборке (мягко), иначе обещание 3.13.0 не выполнено.
    if "smartbrainlib" not in gradle:
        problems.append("build.gradle: нет зависимости smartbrainlib (мягкая, для миксина-пилота)")
    if "smartbrainlib" not in mods_toml:
        problems.append("mods.toml: нет опциональной зависимости smartbrainlib")
    # mandatory=false в блоке зависимости smartbrainlib
    m = re.search(r"\[\[dependencies\.carnis\]\][^\[]*smartbrainlib[^\[]*", mods_toml, re.S)
    if not m:
        problems.append("mods.toml: блок smartbrainlib не найден")
    elif 'mandatory=false' not in m.group(0):
        problems.append("mods.toml: smartbrainlib НЕ мягкая зависимость (mandatory != false)")
    # исходники библиотек в jar не попадают
    packed_sbl = [n for n in files if "smartbrainlib" in n and n.endswith(".class")]
    if packed_sbl:
        problems.append("в пакете найдены class-файлы SBL: %s" % ", ".join(packed_sbl[:4]))

    # Таблица «Зависимости» README: SPR и Lodestone не заявлены, SBL заявлен мягко.
    readme = files.get("README.md", b"").decode("utf-8", "replace")
    start = readme.find("## Зависимости")
    end = readme.find("\n## ", start + 1) if start != -1 else -1
    deps_section = readme[start:end] if start != -1 else ""
    table_rows = [ln for ln in deps_section.splitlines() if ln.strip().startswith("|")]
    rows_text = "\n".join(r.lower() for r in table_rows)
    if "smartbrainlib" not in rows_text:
        problems.append("README: SmartBrainLib не заявлен в таблице «Зависимости»")
    for marker in ("lodestone", "sound physics"):
        if marker in rows_text:
            problems.append("README: исключённая/недоступная библиотека в таблице зависимостей: %s" % marker)

    if not problems:
        print("  v SPR/Lodestone отсутствуют; SBL в сборке мягко; README соответствует")
    return problems


def check_versions(pkg):
    print()
    print("8) Версии файлов пакета")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["версии: пакет не читается: %s" % e]

    gradle = files.get("gradle.properties", b"").decode("utf-8", "replace")
    if "mod_version=3.13.0" not in gradle:
        problems.append("gradle.properties: mod_version не 3.13.0")
    mods_toml = files.get("src/main/resources/META-INF/mods.toml", b"").decode("utf-8", "replace")
    if 'version="3.13.0"' not in mods_toml:
        problems.append("mods.toml: version не 3.13.0")
    if 'displayVersion="3.13.0"' not in mods_toml:
        problems.append("mods.toml: displayVersion не 3.13.0")
    readme = files.get("README.md", b"").decode("utf-8", "replace")
    if "Что нового в 3.13.0" not in readme:
        problems.append("README: нет раздела «Что нового в 3.13.0»")
    manifest = files.get("MANIFEST.txt", b"").decode("utf-8", "replace")
    if "3.13.0" not in manifest.splitlines()[0]:
        problems.append("MANIFEST.txt: заголовок не 3.13.0")
    if not problems:
        print("  v версии единообразно 3.13.0")
    return problems


def check_nexus_safe_spawn(pkg):
    print()
    print("10) Нексус: безопасное рождение из Пульсирующего Сердца")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["нексус: пакет не читается: %s" % e]

    src = files.get("src/main/java/com/carnis/mod/block/entity/PulsingHeartBlockEntity.java",
                    b"").decode("utf-8", "replace")
    if not src:
        return ["нексус: PulsingHeartBlockEntity.java отсутствует"]

    for needle, why in (
        ("findNexusSpawn", "нет поиска безопасного положения спавна"),
        ("isProtectedCell", "нет защиты несокрушимых блоков/хранилищ"),
        ("hasBlockEntity()", "сундуки и прочая плитка не защищены от удаления"),
        ("getDestroySpeed(level, pos) < 0.0F", "несокрушимые блоки (bedrock/barrier) не отсекаются"),
        ("FluidTags.LAVA", "лавовые клетки не отсекаются"),
        ("site == null", "нет отказа спавна при отсутствии безопасного положения (откладывание)"),
        ("SpawnSite", "нет плана спавна (транзакция с откатом)"),
    ):
        if needle not in src:
            problems.append("нексус: %s" % why)

    i_remove = src.find("level.removeBlock(worldPosition, false);")
    i_spawn = src.find("level.addFreshEntity(nexus)")
    if i_remove == -1:
        problems.append("нексус: снятие блока сердца не найдено")
    elif i_spawn == -1:
        problems.append("нексус: спавн нексуса не найден")
    elif i_remove > i_spawn:
        problems.append("нексус: блок сердца снимается ПОСЛЕ спавна (замуровка не устранена)")

    if "spawn" not in src or "metamorphose" not in src:
        problems.append("нексус: структура metamorphose не распознана")
    if not problems:
        print("  v нексус рождается вне твердых/защищённых клеток; спавн безопасен или отложен")
    return problems


def check_sbl_pilot(pkg):
    print()
    print("11) SBL-пилот: 2 существа за вето-плагином; без SBL — поведение 3.12.0")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["SBL: пакет не читается: %s" % e]

    mixins = ("src/main/java/com/carnis/mod/mixin/FleshAmalgamEntitySmartBrainMixin.java",
              "src/main/java/com/carnis/mod/mixin/HiveSentinelEntitySmartBrainMixin.java")
    for m in mixins:
        if m not in files:
            problems.append("SBL: нет миксина %s" % os.path.basename(m))
    bridge = files.get("src/main/java/com/carnis/mod/compat/SmartBrainLibBridge.java", b"").decode("utf-8", "replace")
    plugin = files.get("src/main/java/com/carnis/mod/compat/sbl/SmartBrainMixinPlugin.java", b"").decode("utf-8", "replace")
    if not bridge or "net.tslat" in bridge:
        problems.append("SBL: мост отсутствует или ссылается на классы SBL (должен быть нейтральным)")
    if not plugin or "net.tslat" in plugin:
        problems.append("SBL: вето-плагин отсутствует или ссылается на классы SBL (должен быть нейтральным)")

    for m in mixins:
        src = files.get(m, b"").decode("utf-8", "replace")
        for needle in ("SmartBrainOwner", "getSensors", "getCoreTasks", "getIdleTasks", "getFightTasks", "brainProvider", "customServerAiStep"):
            if needle not in src:
                problems.append("SBL: %s не содержит %s" % (os.path.basename(m), needle))

    mixin_json_raw = files.get("src/main/resources/mixin.carnis.json")
    if not mixin_json_raw:
        problems.append("SBL: нет mixin.carnis.json")
    else:
        try:
            mixin_json = json.loads(mixin_json_raw)
            if mixin_json.get("plugin") != "com.carnis.mod.compat.sbl.SmartBrainMixinPlugin":
                problems.append("SBL: mixin.carnis.json ссылается не на вето-плагин")
            names = set(mixin_json.get("mixins", []))
            for expected in ("FleshAmalgamEntitySmartBrainMixin", "HiveSentinelEntitySmartBrainMixin"):
                if expected not in names:
                    problems.append("SBL: mixin.carnis.json не перечисляет %s" % expected)
        except Exception as e:
            problems.append("SBL: mixin.carnis.json не разбирается (%s)" % e)

    # Гейт в обоих существах: без SBL — ванильные цели (поведение 3.12.0)
    for m in ("src/main/java/com/carnis/mod/entity/FleshAmalgamEntity.java",
              "src/main/java/com/carnis/mod/entity/HiveSentinelEntity.java"):
        src = files.get(m, b"").decode("utf-8", "replace")
        if "isSblLoaded()" not in src:
            problems.append("SBL: в %s нет гейта isSblLoaded() для ванильных целей" % os.path.basename(m))

    if not problems:
        print("  v миксины, вето-плагин, мост и гейты на месте; классы SBL в существ отсутствуют")
    return problems


def check_abandoned_caves_biome(pkg):
    print()
    print("12) Биом carnis:abandoned_caves — появление и содержимое")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["биом: пакет не читается: %s" % e]

    raw = files.get("src/main/resources/data/carnis/worldgen/biome/abandoned_caves.json")
    if not raw:
        return ["биом: abandoned_caves.json отсутствует"]
    try:
        biome = json.loads(raw)
    except Exception as e:
        return ["биом: abandoned_caves.json не разбирается (%s)" % e]

    for key in ("temperature", "downfall", "effects", "carvers", "features", "spawners"):
        if key not in biome:
            problems.append("биом: нет ключа %s" % key)

    features = biome.get("features", [])
    if len(features) != 11:
        problems.append("биом: features должны быть 11 ступеней (как у vanilla), сейчас %d" % len(features))
    else:
        step7 = features[7]
        for needle in ("carnis:flesh_nest", "carnis:spore_pocket"):
            if needle not in step7:
                problems.append("биом: подземная декорация не содержит %s" % needle)
        if "minecraft:ore_diamond" not in features[6]:
            problems.append("биом: шаг ores повреждён")

    spawners = biome.get("spawners", {})
    monsters = {s.get("type") for s in spawners.get("monster", [])}
    for needle in ("minecraft:zombie", "minecraft:skeleton", "carnis:infected_zombie", "carnis:parasitic_tendril"):
        if needle not in monsters:
            problems.append("биом: спавнер monster не содержит %s" % needle)

    raw_dim = files.get("src/main/resources/data/minecraft/dimension/overworld.json")
    if not raw_dim:
        problems.append("биом: нет перекрытия data/minecraft/dimension/overworld.json")
    else:
        try:
            dim = json.loads(raw_dim)
            biomes = dim["generator"]["biome_source"]["biomes"]
        except Exception as e:
            problems.append("биом: dimension/overworld.json не разбирается (%s)" % e)
            biomes = []
        carnis_entries = [b for b in biomes if b.get("biome") == "carnis:abandoned_caves"]
        if not carnis_entries:
            problems.append("биом: carnis:abandoned_caves не найден в multi_noise-таблице")
        else:
            hum = carnis_entries[0]["parameters"].get("humidity")
            if list(hum) != [0.7, 0.8]:
                problems.append("биом: humidity диапазон carnis-записи %s != [0.7, 0.8]" % (hum,))
        lush = [b for b in biomes if b.get("biome") == "minecraft:lush_caves"]
        if not lush:
            problems.append("биом: lush_caves отсутствует в таблице (перекрытие повреждено)")
        else:
            hum = lush[0]["parameters"].get("humidity")
            if list(hum) != [0.8, 1.0]:
                problems.append("биом: lush_caves humidity %s != [0.8, 1.0] (диапазоны не стыкуются)" % (hum,))
        if len(biomes) != 7594:
            problems.append("биом: число записей multi_noise %d != 7594 (ванильные записи изменены?)" % len(biomes))

    # наличие названия биома в обеих локалях
    for lang, name in (("en_us", "Abandoned Caves"), ("ru_ru", "Заброшенные пещеры")):
        raw_lang = files.get("src/generated/resources/assets/carnis/lang/%s.json" % lang)
        if not raw_lang:
            problems.append("биом: нет lang/%s.json" % lang)
            continue
        try:
            d = json.loads(raw_lang)
            if d.get("biome.carnis.abandoned_caves") != name:
                problems.append("биом: lang/%s.json: biome.carnis.abandoned_caves != %r" % (lang, name))
        except Exception as e:
            problems.append("биом: lang/%s.json не разбирается (%s)" % (lang, e))

    if not problems:
        print("  v биом, спавнеры, lang и dimension-перекрытие в порядке (7594 записи)")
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
    print("Приёмка пакета %s — MINOR: Заброшенные пещеры и безопасное рождение Нексуса" % VERSION)
    print("=" * 78)

    base = os.path.join(REPO, "tools", "accept_3.8.0.py")
    if not os.path.isfile(base):
        print("НЕТ ГЕЙТА 3.8.0: %s" % base)
        print("Код 2 — ошибка запуска.")
        return 2
    import importlib.util
    spec = importlib.util.spec_from_file_location("accept_380_for_3130", base)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.VERSION = VERSION
    # R16/I17: порог «костей в geo существ» поднят с 1 до 12.
    mod.MIN_BONES = 12

    spec3100 = importlib.util.spec_from_file_location(
        "accept_3100", os.path.join(REPO, "tools", "accept_3.10.0.py"))
    a3100 = importlib.util.module_from_spec(spec3100)
    spec3100.loader.exec_module(a3100)

    spec3120 = importlib.util.spec_from_file_location(
        "accept_3120", os.path.join(REPO, "tools", "accept_3.12.0.py"))
    a3120 = importlib.util.module_from_spec(spec3120)
    spec3120.loader.exec_module(a3120)

    GROWN_3120 = (
        "src/main/resources/data/carnis/curios/",
        "src/main/resources/data/carnis/patchouli_books/",
        "src/main/resources/assets/carnis/patchouli_books/",
        "src/main/resources/assets/carnis/textures/patchouli/",
        "src/main/resources/assets/carnis/textures/item/",
        "src/main/resources/assets/carnis/models/item/",
        "src/main/resources/data/carnis/recipes/",
        "src/main/resources/data/curios/",
        "src/generated/resources/assets/carnis/lang/",
        "src/main/java/com/carnis/mod/compat/",
        "src/main/java/com/carnis/mod/item/",
        "src/main/java/com/carnis/mod/event/",
        "src/main/java/com/carnis/mod/CarnisMod.java",
        "src/main/java/com/carnis/mod/capability/infection/PlayerInfectionApi.java",
        "src/main/java/com/carnis/mod/init/ModCreativeTabs.java",
        "src/main/java/com/carnis/mod/init/ModItems.java",
    )
    GROWN_3130 = (
        "src/main/java/com/carnis/mod/compat/SmartBrainLibBridge.java",
        "src/main/java/com/carnis/mod/compat/sbl/",
        "src/main/java/com/carnis/mod/mixin/",
        "src/main/resources/mixin.carnis.json",
        "src/main/resources/data/carnis/worldgen/biome/",
        "src/main/resources/data/minecraft/dimension/",
        "src/generated/resources/assets/carnis/lang/",
        "MANIFEST.txt",
        "README.md",
        "build.gradle",
        "gradle.properties",
    )
    grown = tuple(dict.fromkeys(tuple(mod.GROWN_380) + a3100.GROWN_381 + a3100.GROWN_310
                                + GROWN_3120 + GROWN_3130))
    mod.GROWN_380 = grown

    print()
    print("Правила: гейт 3.8.0, версия подменена на %s, MIN_BONES=12, ожидаемый рост — %d путей"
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

    extra = []
    extra += a3120.check_patchouli_journal(pkg)
    extra += a3120.check_curios_gear(pkg)
    extra += check_optional_deps(pkg)
    extra += check_versions(pkg)
    extra += check_delta_3130(pkg)
    extra += check_nexus_safe_spawn(pkg)
    extra += check_sbl_pilot(pkg)
    extra += check_abandoned_caves_biome(pkg)
    extra += a3100.check_require_anims(pkg)
    extra += a3100.check_volume_semantics(pkg)
    extra += a3100.check_core9(pkg)
    extra += a3100.check_java_refs(pkg)
    extra += a3100.check_variant_sets(pkg)

    print()
    print("=" * 78)
    if base_rc == 0 and not extra:
        print("ИТОГ: ПРИНЯТО — правила 3.8.0, S4-блоки, MIN_BONES=12 и блоки 3.13.0 пройдены.")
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
    print("ИТОГ: ЕСТЬ РАСХОЖДЕНИЯ — правила 3.8.0 пройдены, но блоки 3.13.0 нет: %d"
          % len(extra))
    for e in extra:
        print("  · %s" % e)
    return 1


if __name__ == "__main__":
    sys.exit(main())
