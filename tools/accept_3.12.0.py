#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Приёмка пакета 3.12.0 — MINOR: «Полевое снаряжение и журнал исследователя».

Что проверяется дополнительно к базовому гейту 3.8.0 (подмена версии) и
§4-блокам из 3.10.0:

    1б. Своя дельта к 3.11.1. Ровно 13 изменённых файлов, ~99 добавленных,
        0 удалённых. Список — ниже, файл-в-файл.
    5.  Patchouli-журнал: структура книги (data + assets), два языка,
        страницы/рецепты/иллюстрации ссылаются на существующие ресурсы,
        лицензия CC-BY-NC-SA-3.0 указана в README.
    6.  Curios: слот back у игрока, flame_tank в теге back, фильтры в head,
        правило keep-on-death зарегистрировано (DropRulesEvent ALWAYS_KEEP).
    7.  Sound Physics Remastered / SmartBrainLib / Lodestone — отсутствуют
        в сборке (build.gradle, mods.toml), README их не перечисляет как
        поддерживаемые библиотеки (решение владельца от 2026-11-28).
    8.  Версии: gradle.properties mod_version == 3.12.0, mods.toml == 3.12.0,
        README содержит «Что нового в 3.12.0».
    9.  MIN_BONES гейта поднят до 12 (решение R16/I17) — monkey-patch
        accept_3.8.0::MIN_BONES после импорта.

Использование:
    python3 tools/accept_3.12.0.py [путь_к_zip] [путь_к_манифесту]

Коды: 0 — ПРИНЯТО, 1 — ЕСТЬ РАСХОЖДЕНИЯ, 2 — ошибка запуска.
"""
import os
import sys
import json
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

VERSION = "3.12.0"

# Дельта 3.12.0 считается от ПРИНЯТОГО 3.11.1.
DELTA_PREV = os.path.join(REPO, "01-coder", "3.11.1",
                          "project-3.11.1-clean.zip")

DELTA_ALLOW = (
    # версия
    "README.md",
    "gradle.properties",
    "MANIFEST.txt",
    "src/main/resources/META-INF/mods.toml",
    # lang: подписи аксессуаров + заголовка раздела журнала + слот back
    "src/generated/resources/assets/carnis/lang/en_us.json",
    "src/generated/resources/assets/carnis/lang/ru_ru.json",
    # код: доступ к Patchouli рефлексией, фильтры, огнестойкость, keep-on-death
    "src/main/java/com/carnis/mod/CarnisMod.java",
    "src/main/java/com/carnis/mod/capability/infection/PlayerInfectionApi.java",
    "src/main/java/com/carnis/mod/init/ModCreativeTabs.java",
    "src/main/java/com/carnis/mod/init/ModItems.java",
    "src/main/java/com/carnis/mod/item/CodexCarnisItem.java",
    # known bug 3.11.1 (З-26): критерии advancements из кода не совпадали с JSON
    # (read_journal / full_set) — advancements не выдавались никогда
    "src/main/java/com/carnis/mod/event/ProgressionEvents.java",
    # curios: слот back у игрока + новые предметы в тегах
    "src/main/resources/data/carnis/curios/entities/player.json",
    "src/main/resources/data/curios/tags/items/back.json",
    "src/main/resources/data/curios/tags/items/head.json",
)

DELTA_ALLOW_ADDED = (
    # Patchouli: книга (data + assets), 2 языка, 32 записи + 4 категории
    "src/main/resources/data/carnis/patchouli_books/research_journal/book.json",
    "src/main/resources/assets/carnis/patchouli_books/",
    # новые иллюстрации журнала
    "src/main/resources/assets/carnis/textures/patchouli/",
    # полевое снаряжение: код, модели, текстуры, рецепты
    "src/main/java/com/carnis/mod/item/RespiratorItem.java",
    "src/main/java/com/carnis/mod/item/NeuroHelmetItem.java",
    "src/main/java/com/carnis/mod/item/FlameTankItem.java",
    "src/main/java/com/carnis/mod/compat/AccessoryFilters.java",
    "src/main/java/com/carnis/mod/compat/PatchouliJournalBridge.java",
    "src/main/java/com/carnis/mod/event/AccessoryKeepEvents.java",
    "src/main/java/com/carnis/mod/event/AccessoryCurioEvents.java",
    "src/main/resources/assets/carnis/models/item/respirator.json",
    "src/main/resources/assets/carnis/models/item/neuro_helmet.json",
    "src/main/resources/assets/carnis/models/item/flame_tank.json",
    "src/main/resources/assets/carnis/textures/item/respirator.png",
    "src/main/resources/assets/carnis/textures/item/neuro_helmet.png",
    "src/main/resources/assets/carnis/textures/item/flame_tank.png",
    "src/main/resources/data/carnis/recipes/respirator.json",
    "src/main/resources/data/carnis/recipes/neuro_helmet.json",
    "src/main/resources/data/carnis/recipes/flame_tank.json",
)


def check_delta_3120(pkg_path):
    import hashlib
    import zipfile as _zip

    print()
    print("1б) Дельта к принятому 3.11.1 — точные множества добавленных и изменённых")
    if not os.path.isfile(DELTA_PREV):
        print("  x эталона 3.11.1 нет — сверять не с чем")
        return ["дельта 3.12.0: пакета-эталона нет"]

    def files_of(zpath):
        with _zip.ZipFile(zpath) as z:
            return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}

    try:
        cur = files_of(pkg_path)
        prev = files_of(DELTA_PREV)
    except (OSError, _zip.BadZipFile) as e:
        print("  x не читается: %s" % e)
        return ["дельта 3.12.0: пакет не читается"]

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
        print("  v дельта: состав соответствует 3.12.0")
    return problems


def _load_zip(pkg):
    import zipfile
    z = zipfile.ZipFile(pkg)
    return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


def check_patchouli_journal(pkg):
    print()
    print("5) Журнал Исследователя (Patchouli) — структура и целостность")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["журнал: пакет не читается: %s" % e]

    def jload(name):
        raw = files.get(name)
        if raw is None:
            problems.append("журнал: нет файла %s" % name)
            return None
        try:
            return json.loads(raw)
        except Exception as e:
            problems.append("журнал: %s не разбирается (%s)" % (name, e))
            return None

    book = jload("src/main/resources/data/carnis/patchouli_books/research_journal/book.json")
    if book is not None:
        for key, want in (("dont_generate_book", True), ("use_resource_pack", True)):
            if book.get(key) is not want:
                problems.append("журнал: book.json %s != %s" % (key, want))
        if book.get("custom_book_item") != "carnis:research_journal":
            problems.append("журнал: custom_book_item должен быть carnis:research_journal")
        if book.get("advancements_tab") != "carnis":
            problems.append("журнал: advancements_tab должен быть carnis")
        if not book.get("i18n"):
            problems.append("журнал: i18n должен быть true (две локали)")

    langs = ("en_us", "ru_ru")
    entry_counts = {}
    cat_ids = set()
    for lang in langs:
        prefix = "src/main/resources/assets/carnis/patchouli_books/research_journal/%s/" % lang
        cats = sorted(n for n in files
                      if n.startswith(prefix + "categories/") and n.endswith(".json"))
        entries = sorted(n for n in files
                         if n.startswith(prefix + "entries/") and n.endswith(".json"))
        print("  %s: категорий %d, записей %d" % (lang, len(cats), len(entries)))
        if len(cats) < 4:
            problems.append("журнал: %s — меньше 4 категорий" % lang)
        if len(entries) < 32:
            problems.append("журнал: %s — записей %d, ожидалось 32" % (lang, len(entries)))
        cat_names = []
        for c in cats:
            d = jload(c)
            if d is not None:
                cat_names.append(os.path.basename(c)[:-5])
                cat_ids.add(cat_names[-1])
        for e in entries:
            d = jload(e)
            if d is None:
                continue
            cat = d.get("category", "")
            if not cat.startswith("carnis:"):
                problems.append("журнал: %s — категория без carnis:-префикса" % e)
            elif cat.split(":", 1)[1] not in cat_names:
                problems.append("журнал: %s — неизвестная категория %s" % (e, cat))
            pages = d.get("pages") or []
            if not pages:
                problems.append("журнал: %s — нет страниц" % e)
            for page in pages:
                if not isinstance(page, dict):
                    continue
                for img in page.get("images", []) or []:
                    img_path = img.split(":", 1)[1] if ":" in img else img
                    if "carnis:" in img and not any(
                            n.endswith("assets/carnis/" + img_path) for n in files):
                        problems.append("журнал: %s — нет иллюстрации %s" % (e, img))
            adv = d.get("advancement")
            if adv:
                adv_path = "src/main/resources/data/carnis/advancements/%s.json" % adv.split(":", 1)[1]
                if adv.startswith("carnis:") and adv_path not in files:
                    problems.append("журнал: %s — нет advancement %s" % (e, adv))
                if not adv.startswith("carnis:"):
                    problems.append("журнал: %s — чужой advancement %s" % (e, adv))
        entry_counts[lang] = len(entries)

    readme = files.get("README.md", b"").decode("utf-8", "replace")
    if "CC-BY-NC-SA-3.0" not in readme:
        problems.append("README: нет упоминания CC-BY-NC-SA-3.0 (требование Patchouli)")

    if not problems:
        print("  v журнал: книга, %d локали, иллюстрации и advancement-связи — целы"
              % len(langs))
    return problems


def check_curios_gear(pkg):
    print()
    print("6) Curios: слот back, фильтры, keep-on-death")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["curios: пакет не читается: %s" % e]

    def jload(name):
        raw = files.get(name)
        if raw is None:
            problems.append("curios: нет %s" % name)
            return None
        return json.loads(raw)

    player = jload("src/main/resources/data/carnis/curios/entities/player.json")
    if player is not None and "back" not in player.get("slots", []):
        problems.append("curios: игроку не выдан слот back")
    back = jload("src/main/resources/data/curios/tags/items/back.json")
    if back is not None and "carnis:flame_tank" not in back.get("values", []):
        problems.append("curios: flame_tank отсутствует в теге curios:back")
    head = jload("src/main/resources/data/curios/tags/items/head.json")
    if head is not None:
        for item in ("carnis:respirator", "carnis:neuro_helmet"):
            if item not in head.get("values", []):
                problems.append("curios: %s отсутствует в теге curios:head" % item)

    keep_events = files.get("src/main/java/com/carnis/mod/event/AccessoryKeepEvents.java", b"").decode(
        "utf-8", "replace")
    if "DropRulesEvent" not in keep_events or "ALWAYS_KEEP" not in keep_events:
        problems.append("curios: keep-on-death не реализован (DropRulesEvent/ALWAYS_KEEP)")
    carnis_mod = files.get("src/main/java/com/carnis/mod/CarnisMod.java", b"").decode(
        "utf-8", "replace")
    if "AccessoryKeepEvents.class" not in carnis_mod:
        problems.append("curios: AccessoryKeepEvents не зарегистрирован в CarnisMod")
    if "PlayerInfectionApi.java" in "".join(files):
        api = files.get("src/main/java/com/carnis/mod/capability/infection/PlayerInfectionApi.java",
                        b"").decode("utf-8", "replace")
        if "AccessoryFilters.infectionMultiplier" not in api:
            problems.append("curios: фильтры не подключены к экспозиции (PlayerInfectionApi)")
    journal = files.get("src/main/java/com/carnis/mod/item/CodexCarnisItem.java", b"").decode(
        "utf-8", "replace")
    if "tryOpenOnClient" not in journal:
        problems.append("журнал: правый клик не открывает Patchouli (CodexCarnisItem)")
    if "unsafePatchouli" in journal:
        problems.append("журнал: прямой импорт типов Patchouli в CodexCarnisItem")
    if not problems:
        print("  v curios: слот back выдан, фильтры и keep-on-death на месте")
    return problems


def check_excluded_libs(pkg):
    print()
    print("7) Исключённые библиотеки: SPR/SBL/Lodestone отсутствуют в сборке")
    problems = []
    try:
        files = _load_zip(pkg)
    except Exception as e:
        return ["сборка: пакет не читается: %s" % e]

    gradle = files.get("build.gradle", b"").decode("utf-8", "replace").lower()
    mods_toml = files.get("src/main/resources/META-INF/mods.toml", b"").decode("utf-8", "replace").lower()
    for label, blob in (("build.gradle", gradle), ("mods.toml", mods_toml)):
        for lib in ("lodestone", "smartbrainlib", "smarbrainlib", "sound_physics", "soundphysics"):
            if lib in blob:
                problems.append("%s: упоминание исключённой библиотеки %s" % (label, lib))
    readme = files.get("README.md", b"").decode("utf-8", "replace")
    # Проверяем раздел «Зависимости» (от заголовка до следующего раздела):
    # там список того, что реально нужно игроку. Раздел «Сторонние лицензии»
    # — реестр лицензий, а не заявка о поддержке; требование R23 §8 обязывает
    # упомянуть все шесть библиотек именно там, поэтому на весь README
    # подстроки не применяются.
    start = readme.find("## Зависимости")
    end = readme.find("\n## ", start + 1) if start != -1 else -1
    deps_section = readme[start:end] if start != -1 else ""
    table_rows = [ln for ln in deps_section.splitlines()
                  if ln.strip().startswith("|")]
    for row in table_rows:
        lowered = row.lower()
        for marker in ("lodestone", "smartbrainlib", "sound physics"):
            if marker in lowered:
                problems.append("README: исключённая библиотека в таблице зависимостей: %s"
                                % row.strip())
    if not problems:
        print("  v сборка без исключённых библиотек (в сборочных файлах и в разделе зависимостей их нет)")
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
    if "mod_version=3.12.0" not in gradle:
        problems.append("gradle.properties: mod_version не 3.12.0")
    mods_toml = files.get("src/main/resources/META-INF/mods.toml", b"").decode("utf-8", "replace")
    if 'version="3.12.0"' not in mods_toml:
        problems.append("mods.toml: version не 3.12.0")
    if 'displayVersion="3.12.0"' not in mods_toml:
        problems.append("mods.toml: displayVersion не 3.12.0")
    readme = files.get("README.md", b"").decode("utf-8", "replace")
    if "Что нового в 3.12.0" not in readme:
        problems.append("README: нет раздела «Что нового в 3.12.0»")
    manifest = files.get("MANIFEST.txt", b"").decode("utf-8", "replace")
    if "3.12.0" not in manifest.splitlines()[0]:
        problems.append("MANIFEST.txt: заголовок не 3.12.0")
    if not problems:
        print("  v версии единообразно 3.12.0")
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
    print("Приёмка пакета %s — MINOR: полевое снаряжение и журнал исследователя" % VERSION)
    print("=" * 78)

    base = os.path.join(REPO, "tools", "accept_3.8.0.py")
    if not os.path.isfile(base):
        print("НЕТ ГЕЙТА 3.8.0: %s" % base)
        print("Код 2 — ошибка запуска.")
        return 2
    import importlib.util
    spec = importlib.util.spec_from_file_location("accept_380_for_3120", base)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.VERSION = VERSION
    # R16/I17: порог «костей в geo существ» поднят с 1 до 12 (33 существа
    # волны 52 сданы с ≥ 12 костями — проверено).
    mod.MIN_BONES = 12
    spec3100 = importlib.util.spec_from_file_location(
        "accept_3100", os.path.join(REPO, "tools", "accept_3.10.0.py"))
    a3100 = importlib.util.module_from_spec(spec3100)
    spec3100.loader.exec_module(a3100)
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
    grown = tuple(dict.fromkeys(tuple(mod.GROWN_380) + a3100.GROWN_381 + a3100.GROWN_310
                                + GROWN_3120))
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
    extra += check_patchouli_journal(pkg)
    extra += check_curios_gear(pkg)
    extra += check_excluded_libs(pkg)
    extra += check_versions(pkg)
    extra += check_delta_3120(pkg)
    extra += a3100.check_require_anims(pkg)
    extra += a3100.check_volume_semantics(pkg)
    extra += a3100.check_core9(pkg)
    extra += a3100.check_java_refs(pkg)
    extra += a3100.check_variant_sets(pkg)

    print()
    print("=" * 78)
    if base_rc == 0 and not extra:
        print("ИТОГ: ПРИНЯТО — правила 3.8.0, S4-блоки, MIN_BONES=12 и журнал 3.12.0 пройдены.")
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
    print("ИТОГ: ЕСТЬ РАСХОЖДЕНИЯ — правила 3.8.0 пройдены, но блоки 3.12.0 нет: %d"
          % len(extra))
    for e in extra:
        print("  · %s" % e)
    return 1


if __name__ == "__main__":
    sys.exit(main())
