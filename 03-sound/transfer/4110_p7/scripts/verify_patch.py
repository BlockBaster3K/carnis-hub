#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Независимая проверка патча Пакета 7 по эталону Пакета 6.

Пакет 7 меняет 6 файлов Java, добавляет 1 файл Java и 5 файлов `.ogg`, заменяет `sounds.json`
и два файла lang и удаляет 76 файлов резерва. Проверяет то, что не проверяет сборка: состав
патча, смысл правок Java, сам `sounds.json`, звук каждого нового файла, согласованность оверлея
банка, внешнего манифеста пакета и файлов lang. Эталон — распакованный Пакет 6, патч —
`package_patch/` поставки. Числа сверяются с `p7_plan.py` (таблицы поставки), а не с
`p7_patch_code.py` (тот лишь воспроизводит патч).

  A. Состав: ровно 6 изменённых файлов Java, 1 новый файл Java, `sounds.json`, 2 файла lang и
     5 `.ogg` в `assets/carnis/sounds/`; изменённые файлы есть в эталоне и отличаются от него;
     новые — в эталоне отсутствуют; набор новых `.ogg` равен набору из `overlay.json` и
     `diff/new_files.tsv`.
  B. Java: все 7 файлов разбираются без ошибок (tree-sitter); патч побайтово воспроизводится
     скриптом `p7_patch_code.py` из эталона; в `ModSounds` 154 константы — ровно по одной на
     событие `sounds.json`; в дереве Пакета 7 ни одна из 77 удалённых констант не упоминается
     (ни по имени, ни по строке события), все ссылки `ModSounds.X` объявлены, неиспользуемых
     констант не осталось; числа слоя охоты равны `p7_plan.HUNT`; у 37 блоков плоти тип ткани
     из `p7_plan.BLOCK_TYPES`, других вызовов `organic()` нет.
  C. `sounds.json`: 141 прежнее событие в прежнем порядке без изменений, 77 удалённых,
     13 новых в конце; 611 записей, 283 файла, каждый файл существует; у новых событий записи
     ровно по таблице плана.
  D. Звук: каждый новый файл декодируется, 44,1 кГц моно; пик не выше −1,20 dBFS; длина потока
     (granulepos последней страницы Ogg) равна паспортной длительности, LUFS-M отличается от
     цели не больше чем на 0,50 дБ, пик не выше потолка паспорта.
  E. Оверлей: файлы банка и файлы пакета совпадают с `overlay.json`; `source_sha256` — null;
     в эталоне файлов нет.
  F. Манифест: набор путей — манифест Пакета 6 минус 76 удалённых плюс 6 новых; все строки
     сходятся с собранным деревом; изменены ровно 9 файлов патча и `MANIFEST.txt`.
  G. Lang: у каждого из 154 событий ключ субтитра есть в `en_us` и `ru_ru`; 18 добавленных
     ключей имеют тексты из `p7_plan.LANG_ADD`; 77 ключей удалённых событий убраны.
  H. Дерево: 76 удалённых файлов в дереве Пакета 7 отсутствуют, файлы `hive.block_place`
     остались; каждый `.ogg` дерева упомянут в `sounds.json` и наоборот.

Код возврата: 0 — все проверки пройдены; 1 — есть провалы. Отсутствие numpy, декодера или
tree-sitter — провал (fail-closed), а не «не проверено».

Запуск (из каталога поставки):
    PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/verify_patch.py \
        --ref /tmp/work/p7_ref --patch package_patch --overlay bank_overlay/overlay.json \
        --new-files diff/new_files.tsv --removed-files diff/removed_files.tsv --tree /tmp/work/p7_tree \
        --manifest project-4.11.0-p7.manifest.txt \
        --prev-manifest ../4110_p6/project-4.11.0-p6.manifest.txt \
        --report reports/verify_patch.txt
"""
import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
sys.path.insert(0, HERE)
CODE_SCRIPT = os.path.join(HERE, "..", "..", "..", "scripts", "p7_patch_code.py")

REL_SJ = "src/main/resources/assets/carnis/sounds.json"
REL_OGG = "src/main/resources/assets/carnis/sounds/"
JAVA = "src/main/java/com/carnis/mod/"
PEAK_MAX_DBFS = -1.20
LUFS_TOL_DB = 0.50
GRANULE_TOL = 64          # отсчётов: длительность файла должна совпасть с паспортом
KEY_ORDER = ("name", "volume", "pitch", "stream", "weight", "attenuation_distance")
ATTEN_VALUES = (8, 10, 12, 16, 20, 24, 28, 32)
SAMPLE_RATE = 44100
TEXT_EXT = (".java", ".json", ".toml", ".mcmeta", ".properties", ".txt", ".md", ".lang", ".ftl", ".cfg")

fails = []
lines = []


def say(text=""):
    lines.append(text)


def check(ok, text):
    say("  %s %s" % ("ok  " if ok else "FAIL", text))
    if not ok:
        fails.append(text)
    return ok


def sha(data):
    return hashlib.sha256(data).hexdigest()


def sha_file(path):
    with open(path, "rb") as fh:
        return sha(fh.read())


def last_granule(path):
    """granulepos последней страницы Ogg — длина потока в отсчётах."""
    with open(path, "rb") as fh:
        data = fh.read()
    pos, last = 0, None
    while pos + 27 <= len(data):
        if data[pos:pos + 4] != b"OggS":
            raise ValueError("не OggS на смещении %d" % pos)
        gp = struct.unpack_from("<q", data, pos + 6)[0]
        nseg = data[pos + 26]
        pos += 27 + nseg + sum(data[pos + 27:pos + 27 + nseg])
        last = gp
    return last


def read_manifest(path):
    out = {}
    for ln in open(path, encoding="utf-8"):
        ln = ln.rstrip("\n")
        if ln.strip():
            s, p = ln.split("  ", 1)
            out[p] = s
    return out


def rel_of(name):
    """`carnis:hive/x` → `hive/x.ogg` (без префикса пространства имён)."""
    return (name.split(":", 1)[1] if ":" in name else name) + ".ogg"


def num(text, name):
    m = re.search(r"\b%s\s*=\s*([0-9.]+)[FDL]?;" % re.escape(name), text)
    return float(m.group(1)) if m else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--patch", required=True)
    ap.add_argument("--overlay", required=True)
    ap.add_argument("--new-files", required=True)
    ap.add_argument("--removed-files", required=True)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--prev-manifest", required=True)
    ap.add_argument("--code-script", default=CODE_SCRIPT)
    ap.add_argument("--report")
    a = ap.parse_args()

    try:
        import numpy as np
        import soundlab
        import p7_plan as P
        from variants_p7 import targets
    except Exception as exc:  # noqa: BLE001
        print("FAIL: нет numpy/soundlab/p7_plan/variants_p7 (%s)" % exc)
        return 1
    try:
        import tree_sitter_java as tsjava
        from tree_sitter import Language, Parser
        lang = Language(tsjava.language())
        try:
            parser = Parser(lang)
        except TypeError:
            parser = Parser()
            parser.set_language(lang)
    except Exception as exc:  # noqa: BLE001
        print("FAIL: нет tree-sitter/tree-sitter-java (%s)" % exc)
        return 1

    ov = json.load(open(a.overlay, encoding="utf-8"))
    base = {f["rel"]: f for f in ov["files"]}
    tsv = {}
    with open(a.new_files, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            tsv[row["новый_файл"]] = row
    removed_tsv = {}
    with open(a.removed_files, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            removed_tsv[row["файл"]] = row
    changed_java = [JAVA + f for f in P.JAVA_FILES]
    new_java = [JAVA + f for f in P.NEW_JAVA_FILES]
    lang_files = list(P.LANG_FILES)
    removed_set = set(P.REMOVED_EVENTS)

    # ── A. Состав ────────────────────────────────────────────────────────────
    say("A. Состав патча")
    patch = {}
    for dp, _dirs, fs in os.walk(a.patch):
        for f in fs:
            full = os.path.join(dp, f)
            patch[os.path.relpath(full, a.patch).replace(os.sep, "/")] = full
    ogg = sorted(rel[len(REL_OGG):] for rel in patch if rel.startswith(REL_OGG) and rel.endswith(".ogg"))
    java = sorted(rel for rel in patch if rel.startswith(JAVA))
    lang = sorted(rel for rel in patch if rel in lang_files)
    others = sorted(rel for rel in patch if rel not in {REL_OGG + r for r in ogg} and rel not in java and rel not in lang)
    check(sorted(java) == sorted(changed_java + new_java) and others == [REL_SJ] and lang == sorted(lang_files)
          and len(ogg) == P.N_NEW,
          "файлов в патче %d: %d Java (6 изменённых + 1 новый), sounds.json, %d lang и %d .ogg в sounds/"
          % (len(patch), len(java), len(lang), len(ogg)))
    for rel in others:
        if rel != REL_SJ:
            say("      лишний: %s" % rel)
    same = [rel for rel in changed_java if sha_file(patch[rel]) == sha_file(os.path.join(a.ref, rel))]
    check(not same, "все %d изменённых файлов Java есть в эталоне и отличаются от него" % len(changed_java))
    for rel in same:
        say("      не изменился: %s" % rel)
    in_ref = [rel for rel in new_java + [REL_OGG + r for r in ogg] if os.path.lexists(os.path.join(a.ref, rel))]
    check(not in_ref, "новый файл Java и %d файлов .ogg в эталоне отсутствуют" % len(ogg))
    for rel in in_ref:
        say("      уже есть в эталоне: %s" % rel)
    check(set(ogg) == set(base) == set(tsv) and len(base) == P.N_NEW,
          "набор новых файлов совпадает с overlay.json и diff/new_files.tsv (%d)" % len(base))
    check(os.path.isfile(patch.get(REL_SJ, "")) and sha_file(patch[REL_SJ]) != sha_file(os.path.join(a.ref, REL_SJ)),
          "sounds.json патча отличается от эталона")

    # ── B. Java ──────────────────────────────────────────────────────────────
    say("B. Правки Java")
    n_err_total = 0
    for rel in java:
        tree = parser.parse(open(patch[rel], encoding="utf-8").read().encode("utf-8"))
        n_err = 0

        def count(node):
            nonlocal n_err
            if node.type == "ERROR" or node.is_missing:
                n_err += 1
            for ch in node.children:
                count(ch)
        count(tree.root_node)
        n_err_total += n_err
    check(n_err_total == 0, "%d файлов Java разбираются без ошибок (tree-sitter)" % len(java))

    with tempfile.TemporaryDirectory(prefix="p7-verify-") as tmp:
        root = os.path.join(tmp, "pkg")
        out = os.path.join(tmp, "out")
        shutil.copytree(os.path.join(a.ref, "src", "main", "java"), os.path.join(root, "src", "main", "java"))
        os.makedirs(os.path.join(root, "src", "main", "resources", "assets", "carnis"))
        shutil.copyfile(os.path.join(a.ref, REL_SJ), os.path.join(root, REL_SJ))
        shutil.copytree(os.path.join(a.ref, "src", "generated", "resources", "assets", "carnis", "lang"),
                        os.path.join(root, "src", "generated", "resources", "assets", "carnis", "lang"))
        proc = subprocess.run([sys.executable, a.code_script, root, out], capture_output=True, text=True, check=False)
        produced = {}
        for dp, _dirs, fs in os.walk(out):
            for f in fs:
                full = os.path.join(dp, f)
                produced[os.path.relpath(full, out).replace(os.sep, "/")] = sha_file(full)
        want = set(java) | set(lang_files)
        ok = proc.returncode == 0 and set(produced) == want and all(produced[r] == sha_file(patch[r]) for r in want)
        check(ok, "патч побайтово воспроизводится scripts/p7_patch_code.py из Пакета 6: %d файлов %s, других файлов нет"
              % (len(produced), sorted(os.path.basename(r) for r in produced)))
        if proc.returncode != 0:
            say("      p7_patch_code.py: %s" % (proc.stdout + proc.stderr).strip()[:300])

    new = json.load(open(patch[REL_SJ], encoding="utf-8"))
    ref = json.load(open(os.path.join(a.ref, REL_SJ), encoding="utf-8"))
    ms = open(patch[JAVA + "init/ModSounds.java"], encoding="utf-8").read()
    ms0 = open(os.path.join(a.ref, JAVA + "init/ModSounds.java"), encoding="utf-8").read()
    decl = re.findall(r'RegistryObject<SoundEvent>\s+([A-Z0-9_]+)\s*=\s*registerVariableRangeSound\("([a-z0-9_.]+)"\)', ms)
    decl0 = re.findall(r'RegistryObject<SoundEvent>\s+([A-Z0-9_]+)\s*=\s*registerVariableRangeSound\("([a-z0-9_.]+)"\)', ms0)
    const_of = {sid: name for name, sid in decl}
    declared = {n for n, _s in decl}
    new_events = [P.HUNT["event"]] + [m["event"] for m in P.MATERIAL_EVENTS]
    gone = {sid for _n, sid in decl0} - set(const_of)
    check(len(decl) == P.N_EVENTS and len(const_of) == P.N_EVENTS and set(const_of) == set(new)
          and not (removed_set & set(const_of)) and all(e in const_of for e in new_events)
          and gone == removed_set and len(decl0) - len(decl) == P.N_REMOVED_EVENTS - len(new_events),
          "ModSounds: констант %d (было %d, добавлено %d, удалено %d) — ровно по одной на событие sounds.json"
          % (len(decl), len(decl0), len(decl) - len(decl0) + P.N_REMOVED_EVENTS, P.N_REMOVED_EVENTS))
    for e in new_events:
        if e not in const_of:
            say("      нет константы для %s" % e)

    # ссылки в дереве Пакета 7: ни одна удалённая константа не используется
    refs, str_hits = {}, []
    for dp, _dirs, fs in os.walk(os.path.join(a.tree, "src")):
        for f in fs:
            if not f.endswith(TEXT_EXT):
                continue
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, a.tree).replace(os.sep, "/")
            if rel in (JAVA + "init/ModSounds.java", REL_SJ):
                continue
            text = open(p, encoding="utf-8", errors="replace").read()
            if rel.startswith(JAVA):
                for name in re.findall(r"ModSounds\.([A-Z0-9_]+)\b", text):
                    refs.setdefault(name, set()).add(rel)
            for ev in removed_set:
                if re.search(r"(?<![\w.])%s(?![\w.])" % re.escape(ev), text):
                    str_hits.append("%s: %s" % (rel, ev))
    undeclared = sorted(name for name in refs if name not in declared)
    check(not undeclared, "в дереве Пакета 7 на ModSounds.X ссылаются %d констант — все объявлены" % len(refs))
    for name in undeclared:
        say("      нет в ModSounds: %s (%s)" % (name, ", ".join(sorted(refs[name]))))
    check(not str_hits, "ни одно из %d удалённых событий не упоминается строкой в исходниках и ресурсах дерева" % len(removed_set))
    for x in str_hits[:10]:
        say("      x %s" % x)
    orphan = sorted(declared - set(refs))
    check(not orphan, "неиспользуемых констант не осталось: все %d на что-то ссылаются" % len(declared))
    for name in orphan[:10]:
        say("      не используется: %s" % name)

    hh = open(patch[JAVA + "client/sound/HiveAmbientSoundHandler.java"], encoding="utf-8").read()
    co = open(patch[JAVA + "entity/ai/HiveSwarmCoordinator.java"], encoding="utf-8").read()
    mm = open(patch[JAVA + "network/ModMessages.java"], encoding="utf-8").read()
    pk = open(patch[JAVA + "network/packet/ClientboundHuntPulsePacket.java"], encoding="utf-8").read()
    H = P.HUNT
    check(num(hh, "HUNT_SIGNAL_TICKS") == H["client_signal_ticks"] and num(hh, "HUNT_VOLUME") == H["v_code"]
          and num(hh, "HUNT_NEAR_DISTANCE") == H["near_distance"] and num(hh, "HUNT_FAR_DISTANCE") == H["far_distance"]
          and num(hh, "HUNT_FAR_FACTOR") == H["far_factor"]
          and H["v_code_far"] == H["v_code"] * H["far_factor"],
          "клиент: сигнал %d тика, громкость %.2f (дальний множитель %.2f), ближе %.0f блоков — полная, дальше %.0f — %.2f"
          % (H["client_signal_ticks"], H["v_code"], H["far_factor"], H["near_distance"], H["far_distance"], H["far_factor"]))
    check(num(co, "HUNT_RADIUS") == H["server_radius"] and num(co, "HUNT_HOLD_TICKS") == H["server_hold_ticks"]
          and num(co, "HUNT_REFRESH_TICKS") == H["server_refresh_ticks"],
          "сервер: радиус %.0f блоков, окно %d тиков, пакет не чаще раза в %d тиков"
          % (H["server_radius"], H["server_hold_ticks"], H["server_refresh_ticks"]))
    check(H["client_signal_ticks"] >= 2 * H["server_refresh_ticks"],
          "запас сигнала: клиент ждёт %d тика при пакете каждые %d тиков" % (H["client_signal_ticks"], H["server_refresh_ticks"]))
    check('PROTOCOL_VERSION = "%s"' % H["protocol_version"] in mm and mm.count("CHANNEL.messageBuilder(") == 5
          and "ClientboundHuntPulsePacket::handle" in mm and "ClientboundHuntPulsePacket::encode" in mm
          and "public static void sendHuntPulse(ServerPlayer player, float nearest)" in mm,
          "ModMessages: версия протокола %s, пять типов пакетов (новый — PLAY_TO_CLIENT), метод sendHuntPulse" % H["protocol_version"])
    check("public static void onHuntPulse(float nearest)" in hh and "updateHunt(client, level);" in hh
          and "HiveAmbientSoundHandler.onHuntPulse(packet.nearest())" in pk
          and "ModMessages.sendHuntPulse(player, tag.getFloat(HUNT_NEAREST))" in co
          and "if (mob.getTarget() instanceof ServerPlayer hunted) sendHuntPulse(hunted, mob, level);" in co
          and "huntSignalTicks = 0;" in hh and "huntSound.end()" in hh,
          "цепочка «цель моба — игрок → sendHuntPulse → onHuntPulse → updateHunt → HUNT_PULSE» собрана; сброс в reset()")

    st = open(patch[JAVA + "sound/CarnisSoundTypes.java"], encoding="utf-8").read()
    st0 = open(os.path.join(a.ref, JAVA + "sound/CarnisSoundTypes.java"), encoding="utf-8").read()
    st_code = re.sub(r"/\*.*?\*/|//[^\n]*", "", st, flags=re.S)
    st_ok = "organic" not in st_code
    for kind in P.KINDS:
        c = P.KIND_CONST[kind]
        m = re.search(r"public static SoundType %s\(\) \{\s*return flesh\(([^;]*)\);" % P.KIND_FACTORY[kind], st)
        want_refs = ["ModSounds.%s_%s.get()" % (c, s) for s in ("BREAK", "STEP", "PLACE")]
        st_ok = st_ok and bool(m) and all(r in m.group(1) for r in want_refs)
    check(st_ok and "public static SoundType membrane()" in st
          and "ModSounds.HIVE_BLOCK_BREAK.get()" in st and "ModSounds.HIVE_MEMBRANE_STEP.get()" in st,
          "CarnisSoundTypes: четыре фабрики (soft/dense/wet/crunch) ссылаются на свои константы; organic() убран; membrane() на месте")

    mb = open(patch[JAVA + "init/ModBlocks.java"], encoding="utf-8").read()
    got = {}
    for m in re.finditer(r"\b([A-Z0-9_]+)\s*=\s*BLOCKS\.register\(", mb):
        end = mb.index(";", m.end())
        f = re.findall(r"CarnisSoundTypes\.(\w+)\(\)", mb[m.end():end])
        got[m.group(1)] = f[0] if len(f) == 1 else None
    want = {c: P.KIND_FACTORY[k] for c, k in P.BLOCK_TYPES.items()}
    per_kind = {k: sum(1 for v in P.BLOCK_TYPES.values() if v == k) for k in P.KINDS}
    check(all(got.get(c) == f for c, f in want.items()) and "CarnisSoundTypes.organic()" not in mb
          and len(got) == 43 and len(want) == 37,
          "ModBlocks: 37 блоков плоти получили тип ткани (%s), вызовов organic() не осталось, всего блоков %d"
          % (", ".join("%s %d" % (k, per_kind[k]) for k in P.KINDS), len(got)))
    for c in sorted(want):
        if got.get(c) != want[c]:
            say("      %s: %s вместо %s" % (c, got.get(c), want[c]))

    # ── C. sounds.json ───────────────────────────────────────────────────────
    say("C. sounds.json")
    text = open(patch[REL_SJ], encoding="utf-8").read()
    n_entries = sum(len(v["sounds"]) for v in new.values())
    files = {rel_of(e["name"]) for v in new.values() for e in v["sounds"]}
    ref_files = {rel_of(e["name"]) for v in ref.values() for e in v["sounds"]}
    kept = [ev for ev in ref if ev not in removed_set]
    check(text == json.dumps(new, indent=2, ensure_ascii=False),
          "формат записи тот же (2 пробела, без завершающего перевода)")
    check(list(new)[:len(kept)] == kept and len(new) == P.N_EVENTS and list(new)[len(kept):] == new_events
          and all(new[k] == ref[k] for k in kept)
          and all(new[e]["subtitle"] == P.subtitle(e) for e in new_events),
          "событий %d: %d прежних в прежнем порядке без изменений, %d удалённых, новые в конце — %d"
          % (len(new), len(kept), len(removed_set), len(new_events)))
    check(n_entries == P.N_ENTRIES and len(files) == P.N_FILES and len(files - ref_files) == P.N_NEW
          and len(ref_files - files) == P.N_REMOVED_FILES,
          "записей %d, файлов %d (эталон %d + новых %d − удалённых %d)"
          % (n_entries, len(files), len(ref_files), len(files - ref_files), len(ref_files - files)))
    missing = sorted(rel for rel in files if not (os.path.isfile(os.path.join(a.ref, REL_OGG + rel))
                                                 or os.path.isfile(os.path.join(a.patch, REL_OGG + rel))))
    check(not missing, "каждый файл, на который ссылается sounds.json, есть в эталоне или в патче")
    for rel in missing[:10]:
        say("      нет файла: %s" % rel)

    bad_keys, bad_atten, bad_new = [], [], []
    for ev, v in new.items():
        atten = {e.get("attenuation_distance") for e in v["sounds"]}
        if len(atten) != 1:
            bad_atten.append("%s: разные дальности %s" % (ev, sorted(atten, key=str)))
        for e in v["sounds"]:
            if [k for k in KEY_ORDER if k in e] != list(e):
                bad_keys.append("%s: %s" % (ev, ", ".join(e)))
            if e.get("attenuation_distance") not in ATTEN_VALUES or not isinstance(e.get("attenuation_distance"), int):
                bad_atten.append("%s: %r" % (ev, e.get("attenuation_distance")))
    want_hunt = [{"name": "carnis:" + rel[:-4], "volume": H["volume"], "stream": False,
                  "attenuation_distance": H["atten"]} for rel in P.hunt_files()]
    if new[H["event"]]["sounds"] != want_hunt:
        bad_new.append(H["event"])
    for m in P.MATERIAL_EVENTS:
        want_entries = []
        for pitch in P.PITCHES:
            e = {"name": "carnis:" + m["file"][:-4], "pitch": pitch, "attenuation_distance": m["atten"]}
            if m["volume"] is not None:
                e["volume"] = m["volume"]
            want_entries.append({k: e[k] for k in KEY_ORDER if k in e})
        if new[m["event"]]["sounds"] != want_entries:
            bad_new.append(m["event"])
    check(not bad_keys, "у каждой записи ключи идут в порядке %s (отсутствующие у записи пропускаются)"
          % ", ".join(KEY_ORDER))
    for x in bad_keys[:10]:
        say("      x %s" % x)
    check(not bad_atten, "у каждой записи есть attenuation_distance (%s), у события оно одно"
          % ", ".join(str(x) for x in ATTEN_VALUES))
    for x in bad_atten[:10]:
        say("      x %s" % x)
    check(not bad_new, "новые события: записи ровно по таблице p7_plan (слой охоты — 2 файла; материалы — 3 записи с высотой %s)"
          % ", ".join(str(x) for x in P.PITCHES))
    for x in bad_new:
        say("      x %s" % x)

    # ── D. Звук ──────────────────────────────────────────────────────────────
    say("D. Звук (%d новых файлов)" % len(base))
    tgt = targets()
    bad_fmt, bad_len, bad_peak, bad_lufs, bad_ceil = [], [], [], [], []
    worst_peak, worst_len, worst_lufs = -99.0, 0, 0.0
    for rel in sorted(base):
        path = os.path.join(a.patch, REL_OGG + rel)
        try:
            x, sr, _meta = soundlab.decode(path)
        except Exception as exc:  # noqa: BLE001
            bad_fmt.append("%s: не декодируется (%s)" % (rel, exc))
            continue
        if sr != SAMPLE_RATE or x.shape[1] != 1:
            bad_fmt.append("%s: %d Гц, %d каналов" % (rel, sr, x.shape[1]))
        peak = 20.0 * np.log10(max(float(np.abs(x).max()), 1e-12))
        worst_peak = max(worst_peak, peak)
        if peak > PEAK_MAX_DBFS + 1e-6:
            bad_peak.append("%s: %.2f dBFS" % (rel, peak))
        try:
            l1 = soundlab.loudness(x, sr)["lufs_m_max"]
        except Exception as exc:  # noqa: BLE001
            bad_lufs.append("%s: не измерить громкость (%s)" % (rel, exc))
            continue
        t = tgt[rel]
        d = abs(last_granule(path) - round(t["duration_s"] * SAMPLE_RATE))
        dl = abs(l1 - t["lufs_m_max"])
        if peak > t["peak_dbfs"] + 1e-6:
            bad_ceil.append("%s: %.2f dBFS при потолке %.2f" % (rel, peak, t["peak_dbfs"]))
        worst_len = max(worst_len, d)
        worst_lufs = max(worst_lufs, dl)
        if d > GRANULE_TOL:
            bad_len.append("%s: разница %d отсчётов" % (rel, d))
        if dl > LUFS_TOL_DB:
            bad_lufs.append("%s: %.2f дБ" % (rel, dl))
    check(not bad_fmt, "все %d файлов декодируются, 44,1 кГц, моно" % len(base))
    for x in bad_fmt:
        say("      x %s" % x)
    check(not bad_len, "длина потока (granulepos) равна паспортной длительности у всех %d файлов (худшая разница %d отсчётов)"
          % (len(base), worst_len))
    for x in bad_len:
        say("      x %s" % x)
    check(not bad_peak, "пик не выше %.2f dBFS (худший %.2f)" % (PEAK_MAX_DBFS, worst_peak))
    for x in bad_peak:
        say("      x %s" % x)
    check(not bad_ceil, "пик каждого нового файла не выше потолка его паспорта")
    for x in bad_ceil:
        say("      x %s" % x)
    check(not bad_lufs, "LUFS-M отличается от цели паспорта не больше %.2f дБ (худшая разница %.2f)"
          % (LUFS_TOL_DB, worst_lufs))
    for x in bad_lufs:
        say("      x %s" % x)

    # ── E. Оверлей ───────────────────────────────────────────────────────────
    say("E. Оверлей банка")
    ov_dir = os.path.dirname(os.path.abspath(a.overlay))
    bad = []
    for rel, f in sorted(base.items()):
        bank = os.path.join(ov_dir, f["root"], rel)
        if not os.path.isfile(bank) or sha_file(bank) != f["new_sha256"] or os.path.getsize(bank) != f["new_bytes"]:
            bad.append("%s: файл оверлея" % rel)
        pkg = os.path.join(a.patch, REL_OGG + rel)
        if not os.path.isfile(pkg) or sha_file(pkg) != f["new_sha256"] or os.path.getsize(pkg) != f["new_bytes"]:
            bad.append("%s: файл пакета" % rel)
        if f.get("source_sha256") is not None or f.get("source_bytes") is not None:
            bad.append("%s: source_sha256/source_bytes должны быть null" % rel)
        if os.path.lexists(os.path.join(a.ref, REL_OGG + rel)):
            bad.append("%s: файл есть в эталоне" % rel)
    check(not bad and len(base) == P.N_NEW and ov.get("package") == P.PACKAGE,
          "%d файлов оверлея и %d файлов пакета сходятся с overlay.json; в эталоне их нет" % (len(base), len(base)))
    for x in bad:
        say("      x %s" % x)

    # ── F. Манифест ──────────────────────────────────────────────────────────
    say("F. Внешний манифест пакета")
    man = read_manifest(a.manifest)
    prev = read_manifest(a.prev_manifest)
    new_paths = {REL_OGG + rel for rel in base} | set(new_java)
    removed_paths = {REL_OGG + rel for rel in removed_tsv}
    check(len(removed_paths) == P.N_REMOVED_FILES and set(man) == (set(prev) - removed_paths) | new_paths,
          "набор файлов манифеста — манифест Пакета 6 (%d) минус %d удалённых плюс %d новых"
          % (len(prev), len(removed_paths), len(new_paths)))
    bad = sorted(p for p, s in man.items()
                 if not os.path.isfile(os.path.join(a.tree, p)) or sha_file(os.path.join(a.tree, p)) != s)
    check(not bad, "все %d строк манифеста сходятся с собранным деревом" % len(man))
    for x in bad[:10]:
        say("      x %s" % x)
    changed = sorted(p for p in man if p in prev and man[p] != prev[p])
    exp = {REL_SJ, "MANIFEST.txt"} | set(changed_java) | set(lang_files)
    check(set(changed) == exp, "в манифесте изменены ровно %d файлов патча и MANIFEST.txt (изменено %d из %d прежних строк)"
          % (len(exp) - 1, len(changed), len(prev)))
    for x in sorted(set(changed) ^ exp)[:10]:
        say("      расхождение: %s" % x)

    # ── G. Lang ──────────────────────────────────────────────────────────────
    say("G. Субтитры (en_us, ru_ru)")
    langs = {}
    for rel in lang_files:
        try:
            langs[rel] = json.loads(open(patch[rel], encoding="utf-8").read())
        except Exception as exc:  # noqa: BLE001
            langs[rel] = None
            say("      %s: не JSON (%s)" % (rel, exc))
    en, ru = langs[lang_files[0]], langs[lang_files[1]]
    if en is not None and ru is not None:
        no_key = sorted(ev for ev, v in new.items() if v["subtitle"] not in en or v["subtitle"] not in ru)
        check(not no_key, "у всех %d событий sounds.json ключ субтитра есть в обоих файлах lang" % len(new))
        for ev in no_key[:10]:
            say("      нет ключа: %s" % ev)
        bad_add = [k for k, (e, r) in P.LANG_ADD.items() if en.get(k) != e or ru.get(k) != r]
        check(not bad_add and len(P.LANG_ADD) == 18, "18 добавленных ключей (5 Пакета 6 + 13 новых) имеют тексты из p7_plan.LANG_ADD")
        for k in bad_add:
            say("      x %s" % k)
        removed_keys = {ref[ev]["subtitle"] for ev in removed_set}
        left = sorted(k for k in removed_keys if k in en or k in ru)
        check(not left and len(removed_keys) == P.N_REMOVED_EVENTS and set(en) == set(ru)
              and len(en) == len(set(en)),
              "77 ключей удалённых событий убраны; наборы ключей en/ru совпадают (%d ключей)" % len(en))
        for k in left[:10]:
            say("      остался ключ: %s" % k)
    else:
        check(False, "файлы lang разбираются как JSON")

    # ── H. Дерево ────────────────────────────────────────────────────────────
    say("H. Дерево Пакета 7")
    still = sorted(p for p in removed_paths if os.path.lexists(os.path.join(a.tree, p)))
    check(not still, "все %d удалённых файлов в дереве отсутствуют" % len(removed_paths))
    for x in still[:10]:
        say("      остался: %s" % x)
    kept_place = sorted(rel_of(e["name"]) for e in ref["hive.block_place"]["sounds"])
    check(all(os.path.isfile(os.path.join(a.tree, REL_OGG + r)) for r in kept_place) and len(kept_place) == 3
          and all(any(rel_of(e["name"]) == r for v in new.values() for e in v["sounds"]) for r in kept_place),
          "три файла hive.block_place остались в пакете: их играют события block.flesh_*.place")
    on_disk = set()
    for dp, _dirs, fs in os.walk(os.path.join(a.tree, REL_OGG)):
        for f in fs:
            if f.endswith(".ogg"):
                on_disk.add(os.path.relpath(os.path.join(dp, f), os.path.join(a.tree, REL_OGG)).replace(os.sep, "/"))
    check(on_disk == files, "в дереве %d файлов .ogg — ровно те, на которые ссылается sounds.json (сирот %d)"
          % (len(on_disk), len(on_disk - files)))

    say()
    say("ИТОГ: %s" % ("ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ" if not fails else "ПРОВАЛОВ %d" % len(fails)))
    text = "\n".join(lines) + "\n"
    if a.report:
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
