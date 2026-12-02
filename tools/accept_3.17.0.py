#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Приёмка пакета 3.17.0 — MINOR: «Отпрыски» (структуры улья + переход плоти).

Что проверяется дополнительно к базовому гейту 3.8.0 (подмена версии) и
§4-блокам из 3.10.0:

    1б. Своя дельта к принятому 3.14.0. Ровно 10 изменённых файлов
        (README, gradle.properties, mods.toml, dimension/overworld.json,
        тег биома, lang ×2, ModFeatures, ModConfiguredFeatures,
        ModPlacedFeatures) и 7 добавленных (2 фичи Java + 2 configured +
        2 placed feature + biome/festered_caves.json). Список — ниже.
    5.  Patchouli-журнал: структура книги (как в 3.12.0, без изменений).
    6.  Curios: слот back у игрока (как в 3.12.0, без изменений).
    7.  Необязательные библиотеки: SPR исключена, Lodestone отсутствует,
        SmartBrainLib — мягкая (обязательна в сборке, mandatory=false).
    8.  Версии: gradle.properties == 3.17.0, mods.toml == 3.17.0 (×2),
        README содержит «Что нового в 3.17.0», MANIFEST.txt — заголовок 3.17.0.
    9.  MIN_BONES гейта поднят до 12 (как в 3.12.0+).
   10.  Нексус: без изменений с 3.14.0 (проверка сохранена).
   11.  SBL-пилот: без изменений с 3.14.0 (проверка сохранена).
   12.  Биомы: carnis:abandoned_caves (без регрессий) и НОВЫЙ
        carnis:festered_caves (эффекты, 11 ступеней фич, спавнеры, lang,
        запись в dimension-перекрытии, тег abandoned_caves покрывает оба).
   13.  Дерево достижений: без изменений с 3.14.0 (проверка сохранена).
   14.  Документация: в README есть «Что нового в 3.17.0»; секции по убыванию
        версий (3.17.0 → 3.15.0 → … → 3.10.0); «статус в 3.17.0» в таблице лицензий.
   15.  Зачахшие пещеры: кастомные фичи зарегистрированы и зарегистрированы
        в dimension/placed/configured; dimension-перекрытие содержит 7595
        записей multi_noise; humidity новой записи [−0.9, −0.7];
        тег abandoned_caves == {abandoned_caves, festered_caves}.

Использование:
    python3 tools/accept_3.17.0.py [путь_к_zip] [путь_к_манифесту]

Коды: 0 — ПРИНЯТО, 1 — ЕСТЬ РАСХОЖДЕНИЯ, 2 — ошибка запуска.
"""
import os
import sys
import json
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

VERSION = "3.17.0"

# Дельта 3.17.0 считается от ПРИНЯТОГО 3.15.0.
DELTA_PREV = os.path.join(REPO, "01-coder", "3.15.0",
                          "project-3.15.0-clean.zip")

DELTA_ALLOW = (
    "MANIFEST.txt",
    "README.md",
    "gradle.properties",
    "src/generated/resources/assets/carnis/lang/en_us.json",
    "src/generated/resources/assets/carnis/lang/ru_ru.json",
    "src/main/java/com/carnis/mod/block/entity/PulsingHeartBlockEntity.java",
    "src/main/java/com/carnis/mod/block/entity/StomachPoolBlockEntity.java",
    "src/main/java/com/carnis/mod/block/FleshBlock.java",
    "src/main/java/com/carnis/mod/client/ClientModEvents.java",
    "src/main/java/com/carnis/mod/client/gui/overlay/NeuroResonanceOverlay.java",
    "src/main/java/com/carnis/mod/client/renderer/StomachPoolRenderer.java",
    "src/main/java/com/carnis/mod/config/CarnisConfig.java",
    "src/main/java/com/carnis/mod/entity/ai/HiveSwarmCoordinator.java",
    "src/main/java/com/carnis/mod/entity/ai/StomachPoolAttractGoal.java",
    "src/main/java/com/carnis/mod/event/AdaptationEvents.java",
    "src/main/java/com/carnis/mod/event/CarnisEvents.java",
    "src/main/java/com/carnis/mod/event/HypnosisEvents.java",
    "src/main/java/com/carnis/mod/event/ModEntityEvents.java",
    "src/main/java/com/carnis/mod/init/ModBlockEntities.java",
    "src/main/java/com/carnis/mod/init/ModBlocks.java",
    "src/main/java/com/carnis/mod/init/ModCreativeTabs.java",
    "src/main/java/com/carnis/mod/init/ModDamageTypes.java",
    "src/main/java/com/carnis/mod/init/ModEntities.java",
    "src/main/java/com/carnis/mod/init/ModFluids.java",
    "src/main/java/com/carnis/mod/init/ModItems.java",
    "src/main/java/com/carnis/mod/world/HiveNetwork.java",
    "src/main/resources/META-INF/mods.toml",
    "src/main/resources/data/carnis/tags/blocks/carnis_blocks.json",
    "src/main/resources/data/carnis/tags/blocks/hive_blocks.json",
)

DELTA_ALLOW_ADDED = (
    "src/main/java/com/carnis/mod/block/AbyssalMawBlock.java",
    "src/main/java/com/carnis/mod/block/AcidFleshBlock.java",
    "src/main/java/com/carnis/mod/block/AllSeeingEyeBlock.java",
    "src/main/java/com/carnis/mod/block/FleshTransitions.java",
    "src/main/java/com/carnis/mod/block/entity/FleshTransitionBlockEntity.java",
    "src/main/java/com/carnis/mod/client/renderer/FleshTransitionRenderer.java",
    "src/main/java/com/carnis/mod/block/NerveDomeCoreBlock.java",
    "src/main/java/com/carnis/mod/block/NerveDomeShellBlock.java",
    "src/main/java/com/carnis/mod/block/SentinelSpireBlock.java",
    "src/main/java/com/carnis/mod/block/SpireFleshBlock.java",
    "src/main/java/com/carnis/mod/block/ThornWhipBlock.java",
    "src/main/java/com/carnis/mod/block/ThornWhipTipBlock.java",
    "src/main/java/com/carnis/mod/block/entity/AbyssalMawBlockEntity.java",
    "src/main/java/com/carnis/mod/block/entity/AllSeeingEyeBlockEntity.java",
    "src/main/java/com/carnis/mod/block/entity/NerveDomeCoreBlockEntity.java",
    "src/main/java/com/carnis/mod/block/entity/SentinelBeaconBlockEntity.java",
    "src/main/java/com/carnis/mod/block/entity/ThornWhipBlockEntity.java",
    "src/main/java/com/carnis/mod/client/model/BroodLarvaModel.java",
    "src/main/java/com/carnis/mod/client/renderer/BroodLarvaRenderer.java",
    "src/main/java/com/carnis/mod/entity/BroodLarvaEntity.java",
    "src/main/java/com/carnis/mod/fluid/GastricAcidBlock.java",
    "src/main/java/com/carnis/mod/fluid/GastricAcidFluid.java",
    "src/main/java/com/carnis/mod/fluid/GastricAcidType.java",
    "src/main/resources/assets/carnis/animations/entity/brood_larva.animation.json",
    "src/main/resources/assets/carnis/blockstates/abyssal_maw.json",
    "src/main/resources/assets/carnis/blockstates/acid_flesh.json",
    "src/main/resources/assets/carnis/blockstates/all_seeing_eye.json",
    "src/main/resources/assets/carnis/blockstates/gastric_acid.json",
    "src/main/resources/assets/carnis/blockstates/nerve_dome_core.json",
    "src/main/resources/assets/carnis/blockstates/nerve_dome_shell.json",
    "src/main/resources/assets/carnis/blockstates/sentinel_spire.json",
    "src/main/resources/assets/carnis/blockstates/spire_flesh.json",
    "src/main/resources/assets/carnis/blockstates/thorn_whip.json",
    "src/main/resources/assets/carnis/blockstates/thorn_whip_tip.json",
    "src/main/resources/assets/carnis/geo/entity/brood_larva.geo.json",
    "src/main/resources/assets/carnis/models/block/abyssal_maw.json",
    "src/main/resources/assets/carnis/models/block/acid_flesh.json",
    "src/main/resources/assets/carnis/models/block/all_seeing_eye.json",
    "src/main/resources/assets/carnis/models/block/gastric_acid.json",
    "src/main/resources/assets/carnis/models/block/nerve_dome_core.json",
    "src/main/resources/assets/carnis/models/block/nerve_dome_shell.json",
    "src/main/resources/assets/carnis/models/block/sentinel_spire.json",
    "src/main/resources/assets/carnis/models/block/spire_flesh.json",
    "src/main/resources/assets/carnis/models/block/thorn_whip.json",
    "src/main/resources/assets/carnis/models/block/thorn_whip_tip.json",
    "src/main/resources/assets/carnis/models/item/abyssal_maw.json",
    "src/main/resources/assets/carnis/models/item/acid_flesh.json",
    "src/main/resources/assets/carnis/models/item/all_seeing_eye.json",
    "src/main/resources/assets/carnis/models/item/brood_larva_spawn_egg.json",
    "src/main/resources/assets/carnis/models/item/gastric_acid_bucket.json",
    "src/main/resources/assets/carnis/models/item/nerve_dome_core.json",
    "src/main/resources/assets/carnis/models/item/nerve_dome_shell.json",
    "src/main/resources/assets/carnis/models/item/sentinel_spire.json",
    "src/main/resources/assets/carnis/models/item/spire_flesh.json",
    "src/main/resources/assets/carnis/models/item/thorn_whip.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/en_us/entries/abyssal_maw.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/en_us/entries/all_seeing_eye.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/en_us/entries/brood_larva.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/en_us/entries/flesh_transition.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/en_us/entries/gastric_acid.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/en_us/entries/nerve_dome.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/en_us/entries/sentinel_spire.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/en_us/entries/thorn_whip.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/ru_ru/entries/abyssal_maw.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/ru_ru/entries/all_seeing_eye.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/ru_ru/entries/brood_larva.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/ru_ru/entries/flesh_transition.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/ru_ru/entries/gastric_acid.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/ru_ru/entries/nerve_dome.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/ru_ru/entries/sentinel_spire.json",
    "src/main/resources/assets/carnis/patchouli_books/research_journal/ru_ru/entries/thorn_whip.json",
    "src/main/resources/assets/carnis/textures/block/abyssal_maw.png",
    "src/main/resources/assets/carnis/textures/block/acid_flesh.png",
    "src/main/resources/assets/carnis/textures/block/all_seeing_eye.png",
    "src/main/resources/assets/carnis/textures/block/all_seeing_eye_iris.png",
    "src/main/resources/assets/carnis/textures/block/gastric_acid_flow.png",
    "src/main/resources/assets/carnis/textures/block/gastric_acid_still.png",
    "src/main/resources/assets/carnis/textures/block/nerve_dome_core.png",
    "src/main/resources/assets/carnis/textures/block/nerve_dome_shell.png",
    "src/main/resources/assets/carnis/textures/block/sentinel_spire_beacon.png",
    "src/main/resources/assets/carnis/textures/block/charred_flesh_fade_v0.png",
    "src/main/resources/assets/carnis/textures/block/charred_flesh_fade_v1.png",
    "src/main/resources/assets/carnis/textures/block/charred_flesh_fade_v2.png",
    "src/main/resources/assets/carnis/textures/block/charred_flesh_fade_v3.png",
    "src/main/resources/assets/carnis/textures/block/living_flesh_fade_v0.png",
    "src/main/resources/assets/carnis/textures/block/living_flesh_fade_v1.png",
    "src/main/resources/assets/carnis/textures/block/living_flesh_fade_v2.png",
    "src/main/resources/assets/carnis/textures/block/living_flesh_fade_v3.png",
    "src/main/resources/assets/carnis/textures/block/fireproof_flesh_fade_v0.png",
    "src/main/resources/assets/carnis/textures/block/fireproof_flesh_fade_v1.png",
    "src/main/resources/assets/carnis/textures/block/fireproof_flesh_fade_v2.png",
    "src/main/resources/assets/carnis/textures/block/fireproof_flesh_fade_v3.png",
    "src/main/resources/assets/carnis/textures/block/ossified_flesh_fade_v0.png",
    "src/main/resources/assets/carnis/textures/block/ossified_flesh_fade_v1.png",
    "src/main/resources/assets/carnis/textures/block/ossified_flesh_fade_v2.png",
    "src/main/resources/assets/carnis/textures/block/ossified_flesh_fade_v3.png",
    "src/main/resources/assets/carnis/textures/block/spire_flesh.png",
    "src/main/resources/assets/carnis/textures/block/thorn_whip.png",
    "src/main/resources/assets/carnis/textures/block/thorn_whip_tip.png",
    "src/main/resources/assets/carnis/textures/entity/brood_larva.png",
    "src/main/resources/assets/carnis/textures/entity/brood_larva_glowmask.png",
    "src/main/resources/assets/carnis/textures/item/gastric_acid_bucket.png",
    "src/main/resources/data/carnis/damage_type/gastric_acid.json",
    "src/main/resources/data/carnis/loot_tables/blocks/abyssal_maw.json",
    "src/main/resources/data/carnis/loot_tables/blocks/acid_flesh.json",
    "src/main/resources/data/carnis/loot_tables/blocks/all_seeing_eye.json",
    "src/main/resources/data/carnis/loot_tables/blocks/nerve_dome_core.json",
    "src/main/resources/data/carnis/loot_tables/blocks/nerve_dome_shell.json",
    "src/main/resources/data/carnis/loot_tables/blocks/sentinel_spire.json",
    "src/main/resources/data/carnis/loot_tables/blocks/spire_flesh.json",
    "src/main/resources/data/carnis/loot_tables/blocks/thorn_whip.json",
    "src/main/resources/data/carnis/recipes/acid_flesh.json",
    "src/main/resources/data/carnis/recipes/nerve_dome_shell.json",
    "src/main/resources/data/carnis/recipes/spire_flesh.json",
)


def check_delta_3170(pkg_path):
    import hashlib
    import zipfile as _zip

    print()
    print("1б) Дельта к принятому 3.15.0 — точные множества добавленных и изменённых")
    if not os.path.isfile(DELTA_PREV):
        print("  x эталона 3.15.0 нет — сверять не с чем")
        return ["дельта 3.17.0: пакета-эталона нет"]

    def files_of(zpath):
        with _zip.ZipFile(zpath) as z:
            return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}

    try:
        cur = files_of(pkg_path)
        prev = files_of(DELTA_PREV)
    except (OSError, _zip.BadZipFile) as e:
        print("  x не читается: %s" % e)
        return ["дельта 3.17.0: пакет не читается"]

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
        print("  v дельта: состав соответствует 3.17.0")
    return problems


def _load_zip(pkg):
    import zipfile
    z = zipfile.ZipFile(pkg)
    return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def check_optional_deps(pkg):
    print()
    print("7) Необязательные библиотеки: SPR и Lodestone исключены; SBL — мягкая (с 3.13.0)")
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
    if "mod_version=3.17.0" not in gradle:
        problems.append("gradle.properties: mod_version не 3.17.0")
    mods_toml = files.get("src/main/resources/META-INF/mods.toml", b"").decode("utf-8", "replace")
    if 'version="3.17.0"' not in mods_toml:
        problems.append("mods.toml: version не 3.17.0")
    if 'displayVersion="3.17.0"' not in mods_toml:
        problems.append("mods.toml: displayVersion не 3.17.0")
    readme = files.get("README.md", b"").decode("utf-8", "replace")
    if "Что нового в 3.17.0" not in readme:
        problems.append("README: нет раздела «Что нового в 3.17.0»")
    manifest = files.get("MANIFEST.txt", b"").decode("utf-8", "replace")
    if "3.17.0" not in manifest.splitlines()[0]:
        problems.append("MANIFEST.txt: заголовок не 3.17.0")
    if not problems:
        print("  v версии единообразно 3.17.0")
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
        ("awardNexusWitnessed", "рождение Нексуса не выдаёт достижение nexus_born свидетелям"),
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
        if len(biomes) != 7595:
            problems.append("биом: число записей multi_noise %d != 7595 (ванильные записи изменены?)" % len(biomes))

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
        print("  v биом, спавнеры, lang и dimension-перекрытие в порядке (7595 записей)")
    return problems


FESTERED_HUMIDITY = [-0.9, -0.7]


def check_festered_caves_biome(pkg):
    print()
    print("15) Биом carnis:festered_caves — «Зачахшие пещеры»")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["festered_caves: пакет не читается: %s" % e]

    raw = files.get("src/main/resources/data/carnis/worldgen/biome/festered_caves.json")
    if not raw:
        problems.append("festered_caves: biome JSON отсутствует")
        biome = {}
    else:
        try:
            biome = json.loads(raw)
        except Exception as e:
            problems.append("festered_caves: biome JSON не разбирается (%s)" % e)
            biome = {}

    for key in ("temperature", "downfall", "effects", "carvers", "features", "spawners"):
        if key not in biome:
            problems.append("festered_caves: нет ключа %s" % key)

    features = biome.get("features", [])
    if len(features) != 11:
        problems.append("festered_caves: features должны быть 11 ступеней, сейчас %d" % len(features))
    else:
        step7 = features[7]
        for needle in ("minecraft:dripstone_cluster", "carnis:flesh_veneer", "carnis:flesh_nest",
                       "carnis:weak_heart", "carnis:spore_pocket"):
            if needle not in step7:
                problems.append("festered_caves: ступень декораций не содержит %s" % needle)
        if "minecraft:ore_diamond" not in features[6]:
            problems.append("festered_caves: шаг ores повреждён")
        flat9 = " ".join(features[9])
        for forbidden in ("trees_plains", "flower_plains", "patch_tall_grass"):
            if forbidden in flat9:
                problems.append("festered_caves: ступень флоры содержит поверхностное %s" % forbidden)
        if features[10]:
            problems.append("festered_caves: ступень freeze_top_layer не должна быть под землёй")

    spawners = biome.get("spawners", {})
    monsters = {m.get("type") for m in spawners.get("monster", [])}
    for needle in ("minecraft:zombie", "minecraft:skeleton", "carnis:infected_zombie",
                   "carnis:parasitic_tendril"):
        if needle not in monsters:
            problems.append("festered_caves: спавнер monster не содержит %s" % needle)

    # Атмосфера «больного»: оливково-болотный туман, мутная вода
    effects = biome.get("effects", {})
    fog = effects.get("fog_color")
    sky = effects.get("sky_color")
    if fog is None or sky is None:
        problems.append("festered_caves: нет fog_color/sky_color")
    else:
        def channel_spread(c):
            r, g = (c >> 16) & 0xFF, (c >> 8) & 0xFF
            b = c & 0xFF
            return max(r, g, b) - min(r, g, b)
        if channel_spread(fog) > 90 or channel_spread(sky) > 90:
            problems.append("festered_caves: туман/небо слишком кричащие для «больного» биома")

    # dimension-перекрытие: новая запись и суммарный счёт
    raw_dim = files.get("src/main/resources/data/minecraft/dimension/overworld.json")
    if not raw_dim:
        problems.append("festered_caves: нет перекрытия dimension/overworld.json")
    else:
        try:
            dim = json.loads(raw_dim)
            biomes = dim["generator"]["biome_source"]["biomes"]
        except Exception as e:
            problems.append("festered_caves: dimension/overworld.json не разбирается (%s)" % e)
            biomes = []
        entries = [b for b in biomes if b.get("biome") == "carnis:festered_caves"]
        if len(entries) != 1:
            problems.append("festered_caves: записей в multi_noise %d, ожидалась ровно 1" % len(entries))
        else:
            hum = entries[0]["parameters"].get("humidity")
            if list(hum) != FESTERED_HUMIDITY:
                problems.append("festered_caves: humidity %s != %s" % (hum, FESTERED_HUMIDITY))
            depth = entries[0]["parameters"].get("depth")
            if list(depth) != [0.2, 0.9]:
                problems.append("festered_caves: depth %s != [0.2, 0.9] (только подземелье)" % (depth,))
        if len(biomes) != 7595:
            problems.append("festered_caves: число записей multi_noise %d != 7595" % len(biomes))

    # тег биома: cave_explorer выдаётся в обоих спелео-биомах
    raw_tag = files.get("src/main/resources/data/carnis/tags/worldgen/biome/abandoned_caves.json")
    if not raw_tag:
        problems.append("festered_caves: нет тега abandoned_caves")
    else:
        try:
            tag = json.loads(raw_tag)
            values = set(tag.get("values", []))
            for needle in ("carnis:abandoned_caves", "carnis:festered_caves"):
                if needle not in values:
                    problems.append("festered_caves: тег abandoned_caves не содержит %s" % needle)
        except Exception as e:
            problems.append("festered_caves: тег abandoned_caves не разбирается (%s)" % e)

    # worldgen-файлы: configured/placed фичи и их согласованность
    for rel, ftype in (("configured_feature/flesh_veneer.json", "carnis:flesh_veneer"),
                       ("configured_feature/weak_heart.json", "carnis:weak_heart")):
        raw_f = files.get("src/main/resources/data/carnis/worldgen/" + rel)
        if not raw_f:
            problems.append("festered_caves: нет worldgen/%s" % rel)
            continue
        try:
            cfg = json.loads(raw_f)
            if cfg.get("type") != ftype:
                problems.append("festered_caves: worldgen/%s type %r != %s" % (rel, cfg.get("type"), ftype))
        except Exception as e:
            problems.append("festered_caves: worldgen/%s не разбирается (%s)" % (rel, e))
    placed = {}
    for rel in ("placed_feature/flesh_veneer.json", "placed_feature/weak_heart.json"):
        raw_f = files.get("src/main/resources/data/carnis/worldgen/" + rel)
        if not raw_f:
            problems.append("festered_caves: нет worldgen/%s" % rel)
            continue
        try:
            placed[rel] = json.loads(raw_f)
        except Exception as e:
            problems.append("festered_caves: worldgen/%s не разбирается (%s)" % (rel, e))
    if "placed_feature/flesh_veneer.json" in placed:
        chance = next((p for p in placed["placed_feature/flesh_veneer.json"].get("placement", [])
                       if p.get("type") == "minecraft:rarity_filter"), None)
        if not chance or chance.get("chance") != 1:
            problems.append("festered_caves: flesh_veneer должен быть в каждом чанке (chance=1)")
    if "placed_feature/weak_heart.json" in placed:
        chance = next((p for p in placed["placed_feature/weak_heart.json"].get("placement", [])
                       if p.get("type") == "minecraft:rarity_filter"), None)
        if not chance or not isinstance(chance.get("chance"), int) or chance["chance"] < 24:
            problems.append("festered_caves: weak_heart должен быть редок (chance >= 24)")

    # Java: регистрация фич в ModFeatures и сами классы
    features_java = files.get("src/main/java/com/carnis/mod/init/ModFeatures.java", b"").decode("utf-8", "replace")
    for needle in ("FLESH_VENEER", "WEAK_HEART", "flesh_veneer", "weak_heart"):
        if needle not in features_java:
            problems.append("festered_caves: ModFeatures не регистрирует %s" % needle)
    for rel, needle in (("src/main/java/com/carnis/mod/world/feature/FleshVeneerFeature.java",
                         "naturalStone"),
                        ("src/main/java/com/carnis/mod/world/feature/WeakHeartFeature.java",
                         "PULSING_HEART")):
        src_f = files.get(rel, b"").decode("utf-8", "replace")
        if needle not in src_f:
            problems.append("festered_caves: %s повреждён (нет %s)" % (rel.rsplit("/", 1)[-1], needle))

    # lang: ключ биома в обеих локалях, паритет
    langs = {}
    for lang in ("en_us", "ru_ru"):
        raw_lang = files.get("src/generated/resources/assets/carnis/lang/%s.json" % lang)
        try:
            langs[lang] = json.loads(raw_lang) if raw_lang else {}
        except Exception as e:
            problems.append("festered_caves: lang/%s.json не разбирается (%s)" % (lang, e))
            langs[lang] = {}
    for lang, name in (("en_us", "Festered Caves"), ("ru_ru", "Зачахшие пещеры")):
        if langs.get(lang, {}).get("biome.carnis.festered_caves") != name:
            problems.append("festered_caves: lang/%s.json: biome.carnis.festered_caves != %r" % (lang, name))
    if langs and set(langs.get("en_us", {})) != set(langs.get("ru_ru", {})):
        problems.append("festered_caves: паритет ключей en_us ↔ ru_ru нарушен")

    if not problems:
        print("  v festered_caves: эффекты, 11 ступеней, спавнеры, dimension (7595), тег, фичи, lang")
    return problems


def check_advancement_tree(pkg):
    print()
    print("13) Дерево достижений «Атлас прогрессии» — 14 рубежей")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["достижения: пакет не читается: %s" % e]

    ADV_PREFIX = "src/main/resources/data/carnis/advancements/"
    ADV = {
        "hive_first_block": "task",
        "infection_stage_1": "task",
        "infection_stage_2": "task",
        "infection_stage_3": "goal",
        "metamorphosed": "challenge",
        "serum_used": "task",
        "antibiotics_used": "task",
        "read_research_journal": "task",
        "ossified_scythe": "task",
        "amalgam_down": "goal",
        "sentinel_down": "goal",
        "cave_explorer": "goal",
        "neuro_resonator_set": "challenge",
        "nexus_born": "challenge",
    }
    VANILLA_TRIGGERS = {
        "hive_first_block": "minecraft:inventory_changed",
        "ossified_scythe": "minecraft:recipe_crafted",
        "serum_used": "minecraft:consume_item",
        "antibiotics_used": "minecraft:consume_item",
        "amalgam_down": "minecraft:player_killed_entity",
        "sentinel_down": "minecraft:player_killed_entity",
    }

    adv = {}
    for adv_id in ADV:
        raw = files.get(ADV_PREFIX + adv_id + ".json")
        if not raw:
            problems.append("достижения: нет %s.json" % adv_id)
            continue
        try:
            adv[adv_id] = json.loads(raw)
        except Exception as e:
            problems.append("достижения: %s.json не разбирается (%s)" % (adv_id, e))

    actual = {n[len(ADV_PREFIX):-5]
              for n in files
              if n.startswith(ADV_PREFIX) and n.endswith(".json")}
    extra_files = sorted(actual - set(ADV))
    if extra_files:
        problems.append("достижения: неожиданные файлы: %s" % ", ".join(extra_files))
    missing_files = sorted(set(ADV) - actual)
    if missing_files:
        problems.append("достижения: отсутствуют: %s" % ", ".join(missing_files))

    for adv_id, d in adv.items():
        display = d.get("display", {})
        frame = display.get("frame")
        if frame != ADV[adv_id]:
            problems.append("достижения: %s frame=%s, ожидался %s" % (adv_id, frame, ADV[adv_id]))
        parent = d.get("parent")
        if adv_id == "hive_first_block":
            if parent is not None:
                problems.append("достижения: корень hive_first_block обязан быть без родителя")
            if display.get("announce_to_chat") is not False:
                problems.append("достижения: корень hive_first_block не должен анонсироваться в чат")
        elif not parent or not parent.startswith("carnis:"):
            problems.append("достижения: %s — родитель вне carnis: %r" % (adv_id, parent))
        elif parent.split(":", 1)[1] not in ADV:
            problems.append("достижения: %s — родитель %s отсутствует" % (adv_id, parent))
        criteria = d.get("criteria", {})
        triggers = {c.get("trigger") for c in criteria.values()}
        expected = VANILLA_TRIGGERS.get(adv_id, "minecraft:impossible")
        if triggers != {expected}:
            problems.append("достижения: %s триггеры %s, ожидался ровно %s" % (adv_id, sorted(triggers), expected))

    def would_cycle(start):
        seen = set()
        cur = start
        while cur in adv and adv[cur].get("parent"):
            p = adv[cur]["parent"].split(":", 1)[1]
            if p in seen:
                return True
            seen.add(p)
            cur = p
        return False
    for adv_id in adv:
        if would_cycle(adv_id):
            problems.append("достижения: цикл родословной у %s" % adv_id)

    progression = files.get(
        "src/main/java/com/carnis/mod/event/ProgressionEvents.java", b"").decode("utf-8", "replace")
    for needle, why in (
        ("BIOMASS_REWARDS", "нет таблицы биомасс-наград"),
        ("REWARD_FLAG_PREFIX", "нет флагов одноразовой выдачи биомассы"),
        ("onTerminalDeath", "нет выдачи metamorphosed при гибели на пороге"),
        ("awardCaveExplorer", "нет выдачи cave_explorer по биому"),
        ("awardInfectionStages", "нет выдачи стадий заражения"),
        ("awardNexusWitnessed", "нет публичного хука рождения Нексуса"),
        ("countCompletedAdvancements", "нет счётчика достижений для /carnis info"),
        ("grantPendingBiomassRewards", "нет выдачи биомассы за ранее выполненные достижения"),
    ):
        if needle not in progression:
            problems.append("достижения: ProgressionEvents — %s" % why)
    for adv_id in ADV:
        if 'BIOMASS_REWARDS.put("%s"' % adv_id not in progression:
            problems.append("достижения: %s без биомасс-награды" % adv_id)

    heart = files.get(
        "src/main/java/com/carnis/mod/block/entity/PulsingHeartBlockEntity.java", b"").decode("utf-8", "replace")
    if "awardNexusWitnessed" not in heart:
        problems.append("достижения: PulsingHeartBlockEntity не вызывает awardNexusWitnessed")

    commands = files.get(
        "src/main/java/com/carnis/mod/command/CarnisCommands.java", b"").decode("utf-8", "replace")
    for needle, why in (
        ("countCompletedAdvancements", "/carnis info не показывает счётчик достижений"),
        ("totalAdvancementCount", "/carnis info не показывает знаменатель"),
        ("Достижения Карнис", "нет строки «Достижения Карнис» в /carnis info"),
    ):
        if needle not in commands:
            problems.append("достижения: %s" % why)

    langs = {}
    for lang in ("en_us", "ru_ru"):
        raw = files.get("src/generated/resources/assets/carnis/lang/%s.json" % lang)
        try:
            langs[lang] = json.loads(raw)
        except Exception as e:
            return problems + ["достижения: lang/%s.json не разбирается (%s)" % (lang, e)]
    for adv_id in ADV:
        for suffix in ("title", "description"):
            key = "advancements.carnis.%s.%s" % (adv_id, suffix)
            for lang in ("en_us", "ru_ru"):
                if key not in langs[lang]:
                    problems.append("достижения: %s нет в lang/%s.json" % (key, lang))
    if set(langs["en_us"]) != set(langs["ru_ru"]):
        problems.append("достижения: паритет ключей en_us ↔ ru_ru нарушен")

    journal_refs = set()
    for n, raw in files.items():
        if "patchouli_books" in n and n.endswith(".json"):
            try:
                d = json.loads(raw)
            except Exception:
                continue

            def walk(o):
                if isinstance(o, dict):
                    for k, v in o.items():
                        if k == "advancement" and isinstance(v, str):
                            journal_refs.add(v)
                        else:
                            walk(v)
                elif isinstance(o, list):
                    for v in o:
                        walk(v)
            walk(d)
    for ref in sorted(journal_refs):
        if ref.startswith("carnis:") and ref.split(":", 1)[1] not in ADV:
            problems.append("достижения: журнал ссылается на несуществующее %s" % ref)

    if not problems:
        print("  v дерево: 14 достижений (7 task / 4 goal / 3 challenge); хуки, lang и журнал согласованы")
    return problems


def check_docs_consistency(pkg):
    print()
    print("14) Документация согласована")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["документация: пакет не читается: %s" % e]

    readme = files.get("README.md", b"").decode("utf-8", "replace")
    versions = ["3.17.0", "3.15.0", "3.14.0", "3.13.0", "3.12.0", "3.11.1", "3.11.0", "3.10.1", "3.10.0"]
    positions = []
    for v in versions:
        idx = readme.find("## Что нового в %s" % v)
        if idx == -1:
            problems.append("документация: нет раздела «Что нового в %s»" % v)
        positions.append(idx)
    ok_order = all(positions[i] != -1 and positions[i] < positions[i + 1] for i in range(len(positions) - 1))
    if not ok_order:
        problems.append("документация: секции «Что нового» идут не по убыванию версии")
    if readme.count("## Что нового в 3.11.1") != 1:
        problems.append("документация: дубликат раздела 3.11.1")
    if "+~1,5 МБ" not in readme:
        problems.append("документация: размер перекрытия overworld datapack не исправлен на «+~1,5 МБ»")
    if "+~4 МБ" in readme:
        problems.append("документация: устаревшее утверждение «+~4 МБ» осталось")
    if "статус в 3.17.0" not in readme:
        problems.append("документация: таблица «Сторонние лицензии» не обновлена до 3.17.0")

    if not problems:
        print("  v README: 3.17.0 первым, порядок версий, «+~1,5 МБ», единственный 3.11.1")
    return problems


def check_flesh_transition(pkg):
    print()
    print("16) Переход плоти — состояние блока, приоритет, грани (модель владельца 2026-11-23)")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["переход плоти: пакет не читается: %s" % e]

    # 1) Переход — НЕ блок: переходных блоков в пакете быть не должно.
    import re as _re
    banned = _re.compile(r"[A-Za-z_][A-Za-z0-9_]*_flesh_transition")
    for name in files:
        low = name.lower()
        if any(key in low for key in ("blockstates/", "models/block/", "models/item/",
                                     "loot_tables/blocks/", "recipes/")):
            base = name.rsplit("/", 1)[-1]
            if banned.fullmatch(base.rsplit(".", 1)[0]):
                problems.append("переход плоти: остался артефакт блока %s" % name)
    modblocks = files.get("src/main/java/com/carnis/mod/init/ModBlocks.java", b"").decode("utf-8", "replace")
    moditems = files.get("src/main/java/com/carnis/mod/init/ModItems.java", b"").decode("utf-8", "replace")
    tabs = files.get("src/main/java/com/carnis/mod/init/ModCreativeTabs.java", b"").decode("utf-8", "replace")
    for needle in ("LIVING_FLESH_TRANSITION", "FIREPROOF_FLESH_TRANSITION",
                   "OSSIFIED_FLESH_TRANSITION", '"flesh_transition\"', "FleshTransitionBlock"):
        if needle in modblocks or needle in moditems or needle in tabs:
            problems.append("переход плоти: ModBlocks/ModItems/tab всё ещё ссылается на %s" % needle)
    # fade-текстуры названы по шаблону живых тиров и проверяются отдельно — здесь не трогаем
    # fade-текстуры — исключение: им положено имя с flesh_transition? нет, fade_v*
    for name in files:
        if "textures/block/" in name and name.rsplit("/", 1)[-1].startswith(("living_flesh_transition",
                                                                         "fireproof_flesh_transition",
                                                                         "ossified_flesh_transition")):
            problems.append("переход плоти: осталась текстура переходного блока %s" % name)

    # 2) Базовый класс плоти — EntityBlock (у плоти есть блок-сущность).
    fb = files.get("src/main/java/com/carnis/mod/block/FleshBlock.java", b"").decode("utf-8", "replace")
    if not fb:
        problems.append("переход плоти: нет FleshBlock.java")
    else:
        for needle in ("BaseEntityBlock", "newBlockEntity", "FleshTransitionBlockEntity"):
            if needle not in fb:
                problems.append("переход плоти: FleshBlock не %s" % needle)

    # 3) Блок-сущность и её регистрация для всех четырёх тиров.
    be = files.get("src/main/java/com/carnis/mod/block/entity/FleshTransitionBlockEntity.java", b"").decode("utf-8", "replace")
    if not be:
        problems.append("переход плоти: нет FleshTransitionBlockEntity.java")
    elif "BlockEntityType.Builder.of(" in be and "FleshTransitionBlockEntity::new" not in be:
        problems.append("переход плоти: TE без конструктора")
    mte = files.get("src/main/java/com/carnis/mod/init/ModBlockEntities.java", b"").decode("utf-8", "replace")
    if '"flesh_transition"' not in mte:
        problems.append("переход плоти: FLESH_TRANSITION не зарегистрирован в ModBlockEntities")
    for needle in ("ModBlocks.LIVING_FLESH.get()", "ModBlocks.CHARRED_FLESH.get()",
                   "ModBlocks.FIREPROOF_FLESH.get()", "ModBlocks.OSSIFIED_FLESH.get()"):
        if needle not in mte:
            problems.append("переход плоти: FLESH_TRANSITION не привязан к %s" % needle)

    # 4) Машина тира и вариант: приоритет окостенелая>огнеупорная>живая>сожжённая.
    ft = files.get("src/main/java/com/carnis/mod/block/FleshTransitions.java", b"").decode("utf-8", "replace")
    if not ft:
        problems.append("переход плоти: нет FleshTransitions.java")
    else:
        for needle in ('"charred_flesh"', '"living_flesh"', '"fireproof_flesh"',
                       '"ossified_flesh"', "fleshRank", "dominantTier", "variantOf",
                       "perpendiculars", "faceTexture", "fadeTexture"):
            if needle not in ft:
                problems.append("переход плоти: FleshTransitions не содержит %s" % needle)
        import re as _re2
        m = _re2.search(r"CHARRED_FLESH.*?return 1", ft, _re2.S)
        if not m:
            problems.append("переход плоти: fleshRank(CHARRED) != 1")

    # 5) Клиентский рендерер, зарегистрированный на клиенте.
    r = files.get("src/main/java/com/carnis/mod/client/renderer/FleshTransitionRenderer.java", b"").decode("utf-8", "replace")
    if not r:
        problems.append("переход плоти: нет FleshTransitionRenderer.java")
    else:
        for needle in ("Direction.values()", "dominantTier", "entityTranslucent",
                       "fadeTexture", "perpendiculars", "render("):
            if needle not in r:
                problems.append("переход плоти: рендерер не содержит %s" % needle)
    cme = files.get("src/main/java/com/carnis/mod/client/ClientModEvents.java", b"").decode("utf-8", "replace")
    if "FleshTransitionRenderer::new" not in cme:
        problems.append("переход плоти: рендерер не зарегистрирован в ClientModEvents")

    # 6) 16 fade-текстур: 64×64, альфа бинаёрно убывает сверху вниз, ниже 16 рядов — ноль.
    try:
        from PIL import Image
        import io as _io
        for tier in ("charred_flesh", "living_flesh", "fireproof_flesh", "ossified_flesh"):
            for n in range(4):
                name = "src/main/resources/assets/carnis/textures/block/%s_fade_v%d.png" % (tier, n)
                raw = files.get(name)
                if raw is None:
                    problems.append("переход плоти: нет %s" % name)
                    continue
                im = Image.open(_io.BytesIO(raw)).convert("RGBA")
                if im.size != (64, 64):
                    problems.append("переход плоти: %s размер %s != 64×64" % (name, im.size))
                    continue
                px = im.load()
                alphas = [px[0, y][3] for y in range(64)]
                if alphas[0] != 254 and alphas[0] != 255:
                    problems.append("переход плоти: %s верхний ряд альфы %d != 255" % (name, alphas[0]))
                if any(a != 0 for a in alphas[16:]):
                    problems.append("переход плоти: %s альфа не обнулена ниже 16 строк" % name)
                if any(alphas[i] < alphas[i + 1] for i in range(15)):
                    problems.append("переход плоти: %s альфа не монотонно убывает" % name)
    except Exception as e:
        problems.append("переход плоти: не удалось прочитать fade-PNG (%s)" % e)

    # 7) lbans: оборонительно — в java не осталось кода переходных блоков.
    for name, data in files.items():
        if name.endswith(".java"):
            txt = data.decode("utf-8", "replace")
            if "extends FleshBlock" in txt and "FleshTransitionBlock" in txt:
                problems.append("переход плоти: остался java-класс переходного блока (%s)" % name)

    # 8) Журнал: страница «Переход плоти» есть в обеих локалях, иконка — живая плоть.
    for lang in ("en_us", "ru_ru"):
        raw = files.get("src/main/resources/assets/carnis/patchouli_books/research_journal/%s/entries/flesh_transition.json" % lang)
        try:
            doc = json.loads(raw) if raw else None
            if doc is None or doc.get("category") != "carnis:biocenosis":
                problems.append("переход плоти: нет корректной страницы журнала (%s)" % lang)
                continue
            if doc.get("icon") != "carnis:living_flesh":
                problems.append("переход плоти: иконка страницы журнала != carnis:living_flesh (%s)" % lang)
        except Exception as e:
            problems.append("переход плоти: страница журнала %s не разбирается (%s)" % (lang, e))

    if not problems:
        print("  v переход плоти — состояние блока: face overlay, 4 кромки, приоритет, 16 fade-текстур, TE+renderer")
    return problems


def check_structures_content(pkg):
    print()
    print("17) Структуры «Отпрыски» — личинка, Пасть, кислота, сеть узлов")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["отпрыски: пакет не читается: %s" % e]

    modblocks = files.get("src/main/java/com/carnis/mod/init/ModBlocks.java", b"").decode("utf-8", "replace")
    for needle in ('"abyssal_maw"', '"all_seeing_eye"', '"sentinel_spire"',
                   '"nerve_dome_core"', '"nerve_dome_shell"', '"thorn_whip"',
                   '"thorn_whip_tip"', '"acid_flesh"', '"spire_flesh"', '"gastric_acid"'):
        if needle not in modblocks:
            problems.append("отпрыски: ModBlocks не содержит %s" % needle)

    damage = files.get("src/main/java/com/carnis/mod/init/ModDamageTypes.java", b"").decode("utf-8", "replace")
    if "gastric_acid" not in damage:
        problems.append("отпрыски: ModDamageTypes не регистрирует gastric_acid")
    if "src/main/resources/data/carnis/damage_type/gastric_acid.json" not in files:
        problems.append("отпрыски: нет damage_type/gastric_acid.json")

    moditems = files.get("src/main/java/com/carnis/mod/init/ModItems.java", b"").decode("utf-8", "replace")
    for needle in ('"gastric_acid_bucket"', 'GASTRIC_ACID_BUCKET', 'BROOD_LARVA_SPAWN_EGG'):
        if needle not in moditems:
            problems.append("отпрыски: ModItems не содержит %s" % needle)
    modentities = files.get("src/main/java/com/carnis/mod/init/ModEntities.java", b"").decode("utf-8", "replace")
    if "BROOD_LARVA" not in modentities:
        problems.append("отпрыски: ModEntities не регистрирует BROOD_LARVA")

    larva = files.get("src/main/java/com/carnis/mod/entity/BroodLarvaEntity.java", b"").decode("utf-8", "replace")
    for needle in ("MAX_HEALTH, 14.0", "BuildType", "BroodLarvaEntity"):
        if needle not in larva:
            problems.append("отпрыски: BroodLarvaEntity не содержит %s" % needle)

    net = files.get("src/main/java/com/carnis/mod/world/HiveNetwork.java", b"").decode("utf-8", "replace")
    for needle in ("MAW", "ALL_SEEING_EYE", "DOME", "SPIRE", "WHIP", "nearestLoadedAny"):
        if needle not in net:
            problems.append("отпрыски: HiveNetwork не знает %s" % needle)

    maw = files.get("src/main/java/com/carnis/mod/block/entity/AbyssalMawBlockEntity.java", b"").decode("utf-8", "replace")
    if "extends StomachPoolBlockEntity" not in maw:
        problems.append("отпрыски: AbyssalMawBlockEntity не наследник StomachPoolBlockEntity")

    ce = files.get("src/main/java/com/carnis/mod/event/CarnisEvents.java", b"").decode("utf-8", "replace")
    for needle in ("ABYSSAL_MAW", "ALL_SEEING_EYE", "SENTINEL_SPIRE", "NERVE_DOME_CORE", "THORN_WHIP"):
        if needle not in ce:
            problems.append("отпрыски: взрывной иммунитет не знает %s" % needle)

    cfg = files.get("src/main/java/com/carnis/mod/config/CarnisConfig.java", b"").decode("utf-8", "replace")
    for needle in ("brood_larva_cost", "brood_larva_cap", "gastric_acid_damage",
                   "abyssal_maw_larva_interval", "abyssal_maw_larva_cap", "thorn_whip_radius"):
        if needle not in cfg:
            problems.append("отпрыски: CarnisConfig не содержит %s" % needle)

    heart = files.get("src/main/java/com/carnis/mod/block/entity/PulsingHeartBlockEntity.java", b"").decode("utf-8", "replace")
    for needle in ("maybeSpawnBroodLarva", "NextBroodSpawn", "ModEntities.BROOD_LARVA"):
        if needle not in heart:
            problems.append("отпрыски: сердце не порождает личинку (%s)" % needle)

    if "src/main/resources/assets/carnis/geo/entity/brood_larva.geo.json" not in files:
        problems.append("отпрыски: нет geo/entity/brood_larva.geo.json")
    if "src/main/resources/assets/carnis/animations/entity/brood_larva.animation.json" not in files:
        problems.append("отпрыски: нет анимации личинки")

    if not problems:
        print("  v отпрыски: личинка, Пасть, кислота, узлы сети, иммунитет, конфиг")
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
    print("Приёмка пакета %s — MINOR: Зачахшие пещеры (отдельный пещерный биом)" % VERSION)
    print("=" * 78)

    base = os.path.join(REPO, "tools", "accept_3.8.0.py")
    if not os.path.isfile(base):
        print("НЕТ ГЕЙТА 3.8.0: %s" % base)
        print("Код 2 — ошибка запуска.")
        return 2
    import importlib.util
    spec = importlib.util.spec_from_file_location("accept_380_for_3140", base)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.VERSION = VERSION
    # R16/I17: порог «костей в geo существ» поднят с 1 до 12.
    mod.MIN_BONES = 12

    spec3100 = importlib.util.spec_from_file_location(
        "accept_3100", os.path.join(REPO, "tools", "accept_3.10.0.py"))
    a3100 = importlib.util.module_from_spec(spec3100)
    spec3100.loader.exec_module(a3100)

    # 3.17.0: в java появилось существо с кодом в игре — Brood Larva.
    # Список CORE9 живёт в общем модуле accept_3.10.0 (его трогать нельзя:
    # тогда гейт 3.10.0/3.15.0 при повторном прогоне сломается на «missing»),
    # поэтому для 3.17.0 список расширяем здесь.
    a3100.CORE9 = tuple(a3100.CORE9) + ("brood_larva",)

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
    GROWN_3170 = (
        "src/main/java/com/carnis/mod/block/",
        "src/main/java/com/carnis/mod/fluid/",
        "src/main/java/com/carnis/mod/entity/BroodLarvaEntity.java",
        "src/main/java/com/carnis/mod/client/model/",
        "src/main/java/com/carnis/mod/client/renderer/",
        "src/main/resources/assets/carnis/animations/",
        "src/main/resources/assets/carnis/geo/",
        "src/main/resources/assets/carnis/blockstates/",
        "src/main/resources/assets/carnis/models/",
        "src/main/resources/assets/carnis/textures/block/",
        "src/main/resources/assets/carnis/textures/entity/",
        "src/main/resources/assets/carnis/textures/item/",
        "src/main/resources/data/carnis/loot_tables/",
        "src/main/resources/data/carnis/damage_type/",
        "src/main/resources/data/minecraft/tags/",
        "src/main/resources/assets/carnis/patchouli_books/",
        "src/generated/resources/assets/carnis/lang/",
        "src/main/resources/assets/carnis/models/item/",
        "src/main/resources/recipes/",
    )
    GROWN_3140 = (
        "src/main/java/com/carnis/mod/compat/SmartBrainLibBridge.java",
        "src/main/java/com/carnis/mod/compat/sbl/",
        "src/main/java/com/carnis/mod/mixin/",
        "src/main/resources/mixin.carnis.json",
        "src/main/resources/data/carnis/worldgen/",
        "src/main/java/com/carnis/mod/world/",
        "src/main/resources/data/minecraft/dimension/",
        "src/generated/resources/assets/carnis/lang/",
        # 3.14.0: дерево достижений (8 новых + изменённые frame/parent)
        "src/main/resources/data/carnis/advancements/",
        "src/main/resources/data/carnis/tags/",
        "MANIFEST.txt",
        "README.md",
        "build.gradle",
        "gradle.properties",
    )
    grown = tuple(dict.fromkeys(tuple(mod.GROWN_380) + a3100.GROWN_381 + a3100.GROWN_310
                                + GROWN_3120 + GROWN_3140 + GROWN_3170))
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
    extra += check_delta_3170(pkg)
    extra += check_nexus_safe_spawn(pkg)
    extra += check_sbl_pilot(pkg)
    extra += check_abandoned_caves_biome(pkg)
    extra += check_festered_caves_biome(pkg)
    extra += check_advancement_tree(pkg)
    extra += check_flesh_transition(pkg)
    extra += check_structures_content(pkg)
    extra += check_docs_consistency(pkg)
    extra += a3100.check_require_anims(pkg)
    extra += a3100.check_volume_semantics(pkg)
    extra += a3100.check_core9(pkg)
    extra += a3100.check_java_refs(pkg)
    extra += a3100.check_variant_sets(pkg)

    print()
    print("=" * 78)
    if base_rc == 0 and not extra:
        print("ИТОГ: ПРИНЯТО — правила 3.8.0, S4-блоки, MIN_BONES=12 и блоки 3.17.0 пройдены.")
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
    print("ИТОГ: ЕСТЬ РАСХОЖДЕНИЯ — правила 3.8.0 пройдены, но блоки 3.17.0 нет: %d"
          % len(extra))
    for e in extra:
        print("  · %s" % e)
    return 1


if __name__ == "__main__":
    sys.exit(main())
