#!/usr/bin/env python3
"""Build the Package 0 patch for Carnis 4.11.0 (sanitation, no synthesis).

Inputs:
    --ref   unpacked `01-coder/4.11.0/project-4.11.0-clean.zip` (reference)
    --cyst  `incubation_cyst_ambient_01.ogg` produced by `cyst_edge_fix.py`
Output:
    --out   directory with the same layout as the package `src/` tree:
                src/main/java/com/carnis/mod/init/ModSounds.java
                src/main/resources/assets/carnis/sounds.json
                src/main/resources/assets/carnis/sounds/entity/incubation_cyst_ambient_01.ogg
                src/generated/resources/assets/carnis/lang/en_us.json
                src/generated/resources/assets/carnis/lang/ru_ru.json

Changes (made at text level, so the diff against the reference stays minimal):
    ModSounds.java  +104 constants for the sleeping `entity.infected_*` events,
                    -1 dead duplicate registration (FLESH_AMALGAM_AMBIENT)
    sounds.json     -1 event `flesh_amalgam_ambient`; its file stays, the live
                    event `hive.amalgam_breath` plays it
    lang en/ru      +104 subtitle keys, -8 orphan keys, -1 key of the removed
                    event
    cyst ambient    edge-fixed audio file (see `cyst_edge_fix.py`)

Deliberately NOT changed:
    FLAMETHROWER_FIRE  allowlist Z-26 / T-3190 calls it a reserve and says it
                       is too early to delete; see `alternatives/`.
    `carnis.research_journal.subtitle`  used by the Patchouli `book.json`.
    `stream: true` on short one-shots  design question, see README.

The script is fail-closed: every event, file and key it touches is checked
against the reference first, and nothing is written if a check fails.
"""
import argparse
import json
import os
import re
import shutil
import sys

REL_JAVA = "src/main/java/com/carnis/mod/init/ModSounds.java"
REL_SJ = "src/main/resources/assets/carnis/sounds.json"
REL_CYST = "src/main/resources/assets/carnis/sounds/entity/incubation_cyst_ambient_01.ogg"
REL_LANG = {
    "en_us": "src/generated/resources/assets/carnis/lang/en_us.json",
    "ru_ru": "src/generated/resources/assets/carnis/lang/ru_ru.json",
}

# (id, English name, Russian name). Russian names are the official vanilla
# ones: 1.20.1 for all mobs that exist there, 1.21.4 for bogged / breeze /
# creaking (they do not exist in 1.20.1). The mod has no entity names for
# these mobs yet, so the subtitles use the base mob name, like the seven
# already registered sets ("Enderman: Idle" / "Эндермен: урчит").
MOBS = [
    ("blaze", "Blaze", "Всполох"),
    ("bogged", "Bogged", "Болотник"),
    ("breeze", "Breeze", "Вихрь"),
    ("cave_spider", "Cave Spider", "Пещерный паук"),
    ("creaking", "Creaking", "Скрипун"),
    ("drowned", "Drowned", "Утопленник"),
    ("elder_guardian", "Elder Guardian", "Древний страж"),
    ("endermite", "Endermite", "Эндермит"),
    ("ghast", "Ghast", "Гаст"),
    ("guardian", "Guardian", "Страж"),
    ("hoglin", "Hoglin", "Хоглин"),
    ("husk", "Husk", "Кадавр"),
    ("illusioner", "Illusioner", "Иллюзор"),
    ("magma_cube", "Magma Cube", "Магмовый куб"),
    ("phantom", "Phantom", "Фантом"),
    ("piglin", "Piglin", "Пиглин"),
    ("piglin_brute", "Piglin Brute", "Брутальный пиглин"),
    ("shulker", "Shulker", "Шалкер"),
    ("silverfish", "Silverfish", "Чешуйница"),
    ("stray", "Stray", "Зимогор"),
    ("vex", "Vex", "Вредина"),
    ("warden", "Warden", "Хранитель"),
    ("wither", "Wither", "Визер"),
    ("wither_skeleton", "Wither Skeleton", "Визер-скелет"),
    ("zoglin", "Zoglin", "Зоглин"),
    ("zombie_villager", "Zombie Villager", "Крестьянин-зомби"),
]

# (role, English suffix, Russian suffix) — the wording of the seven sets that
# are already registered.
ROLES = [
    ("ambient", "Idle", "урчит"),
    ("attack", "Attacks", "атакует"),
    ("hurt", "Hurt", "получает урон"),
    ("death", "Dies", "погибает"),
]

DEAD_CONST = "FLESH_AMALGAM_AMBIENT"
DEAD_EVENT = "flesh_amalgam_ambient"
DEAD_KEY = "carnis.subtitle.flesh_amalgam_ambient"

# Subtitle keys with no event behind them; each has a live twin that stays
# (`carnis.subtitle.hive_amalgam_shuffle`, `...spawn_skeleton_whip`, ...).
ORPHAN_KEYS = [
    "carnis.subtitle.amalgam_shuffle",
    "carnis.subtitle.amalgam_slam",
    "carnis.subtitle.hive_spawn_skeleton_whip",
    "carnis.subtitle.hive_spawn_skeleton_blade",
    "carnis.subtitle.hive_spawn_skeleton_bonecrack",
    "carnis.subtitle.spawn_creeper_sac",
    "carnis.subtitle.spawn_creeper_crawl",
    "carnis.subtitle.spawn_creeper_detonate",
]

# Anchor: the last infected subtitle key in both language files.
LANG_ANCHOR = "carnis.subtitle.infected_ravager_death"

RE_CONST = re.compile(
    r"RegistryObject\s*<\s*SoundEvent\s*>\s+([A-Z0-9_]+)\s*=\s*[^;]*?\"([^\"]+)\"",
    re.S)

JAVA_COMMENT = [
    "    // Sound sets for infected mobs that have no entity class in 4.11.0 yet:",
    "    // registered so the sounds.json events and subtitles resolve; no call sites.",
]


class Fail(Exception):
    pass


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def const_name(mob, role):
    return "INFECTED_%s_%s" % (mob.upper(), role.upper())


def event_key(mob, role):
    return "entity.infected_%s.%s" % (mob, role)


def lang_key(mob, role):
    return "carnis.subtitle.infected_%s_%s" % (mob, role)


def check_reference(ref):
    """Everything the patch relies on must hold in the reference package."""
    sj = json.loads(read(os.path.join(ref, REL_SJ)))
    java = read(os.path.join(ref, REL_JAVA))
    by_name = dict(RE_CONST.findall(java))            # constant -> event key
    by_key = dict((k, n) for n, k in by_name.items())  # event key -> constant
    consts = by_name
    langs = {lg: json.loads(read(os.path.join(ref, p))) for lg, p in REL_LANG.items()}
    used_subtitles = {b.get("subtitle") for b in sj.values() if isinstance(b, dict)}

    if DEAD_CONST not in by_name or by_name[DEAD_CONST] != DEAD_EVENT:
        raise Fail("reference: %s is not registered as expected" % DEAD_CONST)
    if DEAD_EVENT not in sj:
        raise Fail("reference: event %s not found" % DEAD_EVENT)
    if sj[DEAD_EVENT].get("subtitle") != DEAD_KEY:
        raise Fail("reference: event %s has another subtitle" % DEAD_EVENT)
    refs = [s["name"] for s in sj[DEAD_EVENT]["sounds"]]
    if refs != ["carnis:entity/flesh_amalgam_ambient"]:
        raise Fail("reference: event %s has unexpected files %s" % (DEAD_EVENT, refs))
    live = sj.get("hive.amalgam_breath", {}).get("sounds", [])
    if "carnis:entity/flesh_amalgam_ambient" not in [s["name"] for s in live]:
        raise Fail("reference: hive.amalgam_breath does not use the file of %s" % DEAD_EVENT)

    for mob, _en, _ru in MOBS:
        for role, _e, _r in ROLES:
            ev, key, cn = event_key(mob, role), lang_key(mob, role), const_name(mob, role)
            if ev not in sj:
                raise Fail("reference: event %s not found" % ev)
            if sj[ev].get("subtitle") != key:
                raise Fail("reference: %s subtitle is %r, expected %r"
                           % (ev, sj[ev].get("subtitle"), key))
            files = [s["name"] for s in sj[ev]["sounds"]]
            if files != ["carnis:entity/infected_%s_%s_01" % (mob, role)]:
                raise Fail("reference: %s has unexpected files %s" % (ev, files))
            for f in files:
                rel = f.split(":", 1)[1] + ".ogg"
                if not os.path.isfile(os.path.join(ref, "src/main/resources/assets/carnis/sounds", rel)):
                    raise Fail("reference: file %s not found" % rel)
            if ev in by_key or cn in by_name:
                raise Fail("reference: %s / %s is already registered" % (ev, cn))
            for lg, table in langs.items():
                if key in table:
                    raise Fail("reference: %s already has key %s" % (lg, key))

    for lg, table in langs.items():
        for key in ORPHAN_KEYS + [DEAD_KEY]:
            if key not in table:
                raise Fail("reference: %s has no key %s" % (lg, key))
        if LANG_ANCHOR not in table:
            raise Fail("reference: %s has no anchor %s" % (lg, LANG_ANCHOR))
    for key in ORPHAN_KEYS:
        if key in used_subtitles:
            raise Fail("reference: key %s is used by an event" % key)
    if "carnis.research_journal.subtitle" not in langs["en_us"]:
        raise Fail("reference: Patchouli key carnis.research_journal.subtitle is missing")

    if len(consts) != 110 or len(sj) != 214:
        raise Fail("reference: expected 110 constants / 214 events, got %d / %d"
                   % (len(consts), len(sj)))
    return sj, consts, langs


def patch_java(text):
    lines = text.split("\n")
    # -1 dead duplicate registration (two lines plus the blank line after it)
    i = next((n for n, ln in enumerate(lines) if " " + DEAD_CONST + " =" in ln), None)
    if i is None or "registerVariableRangeSound(\"%s\")" % DEAD_EVENT not in lines[i + 1]:
        raise Fail("ModSounds.java: %s declaration not found" % DEAD_CONST)
    if lines[i + 2] != "":
        raise Fail("ModSounds.java: no blank line after %s" % DEAD_CONST)
    del lines[i:i + 3]
    # +104 constants before the private constructor
    j = next((n for n, ln in enumerate(lines) if ln == "    private ModSounds() {"), None)
    if j is None or lines[j - 1] != "":
        raise Fail("ModSounds.java: constructor anchor not found")
    block = list(JAVA_COMMENT)
    for mob, _en, _ru in MOBS:
        for role, _e, _r in ROLES:
            block.append("    public static final RegistryObject<SoundEvent> %s ="
                         % const_name(mob, role))
            block.append("            registerVariableRangeSound(\"%s\");" % event_key(mob, role))
    lines[j:j] = block
    return "\n".join(lines)


def patch_sounds_json(text):
    lines = text.split("\n")
    i = next((n for n, ln in enumerate(lines) if ln == '  "%s": {' % DEAD_EVENT), None)
    if i is None:
        raise Fail("sounds.json: event %s not found" % DEAD_EVENT)
    j = next((n for n in range(i + 1, len(lines)) if lines[n] == "  },"), None)
    if j is None:
        raise Fail("sounds.json: end of event %s not found" % DEAD_EVENT)
    try:
        body = json.loads("{" + "\n".join(lines[i:j + 1]).rstrip(",") + "}")
    except ValueError as exc:
        raise Fail("sounds.json: event %s does not parse: %s" % (DEAD_EVENT, exc))
    if body.get(DEAD_EVENT, {}).get("subtitle") != DEAD_KEY:
        raise Fail("sounds.json: %s subtitle mismatch" % DEAD_EVENT)
    del lines[i:j + 1]
    return "\n".join(lines)


def patch_lang(text, lang):
    lines = text.split("\n")
    drop = set(ORPHAN_KEYS + [DEAD_KEY])
    kept, removed = [], []
    for ln in lines:
        m = re.match(r'\s*"([^"]+)":\s*', ln)
        if m and m.group(1) in drop:
            removed.append(m.group(1))
            continue
        kept.append(ln)
    if sorted(removed) != sorted(drop):
        raise Fail("%s: removed %s, expected %s" % (lang, sorted(removed), sorted(drop)))
    a = next((n for n, ln in enumerate(kept) if '"%s"' % LANG_ANCHOR in ln), None)
    if a is None or not kept[a].rstrip().endswith(","):
        raise Fail("%s: anchor line not found or not comma-terminated" % lang)
    names = {"en_us": 1, "ru_ru": 2}
    block = []
    for mob in MOBS:
        for role in ROLES:
            value = "%s: %s" % (mob[names[lang]], role[names[lang]])
            block.append('  "%s": "%s",' % (lang_key(mob[0], role[0]), value))
    kept[a + 1:a + 1] = block
    return "\n".join(kept)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--cyst", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    try:
        check_reference(a.ref)
        java = patch_java(read(os.path.join(a.ref, REL_JAVA)))
        sj = patch_sounds_json(read(os.path.join(a.ref, REL_SJ)))
        langs = {lg: patch_lang(read(os.path.join(a.ref, p)), lg) for lg, p in REL_LANG.items()}
        en = json.loads(langs["en_us"])
        ru = json.loads(langs["ru_ru"])
        if set(en) != set(ru):
            raise Fail("lang parity broken after patching")
        json.loads(sj)
        if not os.path.isfile(a.cyst):
            raise Fail("cyst file not found: %s" % a.cyst)
    except Fail as exc:
        print("FAIL: %s" % exc)
        return 1

    write(os.path.join(a.out, REL_JAVA), java)
    write(os.path.join(a.out, REL_SJ), sj)
    for lg, p in REL_LANG.items():
        write(os.path.join(a.out, p), langs[lg])
    dst = os.path.join(a.out, REL_CYST)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(a.cyst, dst)

    print("patch written to %s" % a.out)
    print("  ModSounds.java  %s" % REL_JAVA)
    print("  sounds.json     %s" % REL_SJ)
    print("  lang en_us      %s" % REL_LANG["en_us"])
    print("  lang ru_ru      %s" % REL_LANG["ru_ru"])
    print("  audio           %s" % REL_CYST)
    return 0


if __name__ == "__main__":
    sys.exit(main())
