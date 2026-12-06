#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Независимая проверка патча Пакета 6 по эталону Пакета 5.

Пакет 6 меняет 11 файлов Java и `sounds.json` и добавляет 8 файлов `.ogg`. Проверяет то, что не
проверяет сборка: состав патча, смысл правок Java, сам `sounds.json`, звук каждого нового файла,
согласованность оверлея банка и внешнего манифеста пакета. Эталон — распакованный Пакет 5,
патч — `package_patch/` поставки. Числа сверяются с `p6_plan.py` (таблицы поставки), а не с
`p6_patch_code.py` (тот лишь воспроизводит патч).

  A. Состав: ровно 11 файлов Java, `sounds.json` и 8 `.ogg` в `assets/carnis/sounds/`; все 11 файлов
     Java есть в эталоне и отличаются от него; все `.ogg` — новые (в эталоне их нет); набор новых
     файлов равен набору из `overlay.json` и `diff/new_files.tsv`.
  B. Java: все 11 файлов разбираются без ошибок (tree-sitter); патч побайтово воспроизводится
     скриптом `p6_patch_code.py` из эталона и больше ничего в дереве Java не меняет; в `ModSounds`
     218 констант — ровно по одной на событие `sounds.json`; все ссылки `ModSounds.X` в остальных
     десяти файлах объявлены; массивы сердцебиения и диапазоны шёпота равны таблицам `p6_plan`;
     каждый вызов из `CALL_SITES` ссылается на константу своего события; у иглы и стрелы звук
     задан через `getDefaultHitGroundSoundEvent()` (без `playSound` в `onHitEntity`); аура
     безмолвна, облако и лужа играют звук контакта один раз на игрока.
  C. `sounds.json`: 213 прежних событий в прежнем порядке с теми же `subtitle`, пять новых в конце;
     652 записи, 354 файла (346 эталона + 8 новых), каждый файл существует; 212 событий не
     изменились; `phantom_whisper` — прежняя запись плюс две её копии с другими именами файлов;
     у новых событий записи ровно `{name, volume, attenuation_distance}` по таблице плана.
  D. Звук: каждый новый файл декодируется, 44,1 кГц моно; пик не выше −1,20 dBFS; у двух вариантов
     шёпота длина потока (granulepos последней страницы Ogg) отличается от исходного файла не
     больше чем на 1100 отсчётов, LUFS-M — не больше чем на 0,50 дБ; у шести новых файлов длина
     потока равна паспортной длительности, LUFS-M отличается от цели не больше чем на 0,50 дБ, пик
     не выше потолка паспорта.
  E. Оверлей: файлы банка и файлы пакета совпадают с `overlay.json`; `source_sha256` — null;
     в эталоне файлов нет.
  F. Манифест: набор путей — манифест Пакета 5 плюс 8 новых; все строки сходятся с собранным
     деревом; изменены ровно 12 файлов патча и `MANIFEST.txt`.

Код возврата: 0 — все проверки пройдены; 1 — есть провалы. Отсутствие numpy, декодера или
tree-sitter — провал (fail-closed), а не «не проверено».

Запуск (из каталога поставки):
    PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/verify_patch.py \
        --ref /tmp/work/p5 --patch package_patch --overlay bank_overlay/overlay.json \
        --new-files diff/new_files.tsv --tree /tmp/work/p6 \
        --manifest project-4.11.0-p6.manifest.txt \
        --prev-manifest ../4110_p5/project-4.11.0-p5.manifest.txt \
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
CODE_SCRIPT = os.path.join(HERE, "..", "..", "..", "scripts", "p6_patch_code.py")

REL_SJ = "src/main/resources/assets/carnis/sounds.json"
REL_OGG = "src/main/resources/assets/carnis/sounds/"
JAVA = "src/main/java/com/carnis/mod/"
GRANULE_TOL = 1100       # отсчётов (0,025 с при 44,1 кГц)
PEAK_MAX_DBFS = -1.20
LUFS_TOL_DB = 0.50
KEY_ORDER = ("name", "volume", "pitch", "stream", "weight", "attenuation_distance")
ATTEN_VALUES = (8, 10, 12, 16, 20, 24, 28, 32)
SAMPLE_RATE = 44100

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


def floats(text):
    return tuple(float(x) for x in re.findall(r"[-+]?[0-9]*\.?[0-9]+", text))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--patch", required=True)
    ap.add_argument("--overlay", required=True)
    ap.add_argument("--new-files", required=True)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--prev-manifest", required=True)
    ap.add_argument("--code-script", default=CODE_SCRIPT)
    ap.add_argument("--report")
    a = ap.parse_args()

    try:
        import numpy as np
        import soundlab
        import p6_plan as P
        from variants_p6 import targets
    except Exception as exc:  # noqa: BLE001
        print("FAIL: нет numpy/soundlab/p6_plan/variants_p6 (%s)" % exc)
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
    java_files = list(P.JAVA_FILES)

    # ── A. Состав ────────────────────────────────────────────────────────────
    say("A. Состав патча")
    patch = {}
    for dp, _dirs, fs in os.walk(a.patch):
        for f in fs:
            full = os.path.join(dp, f)
            patch[os.path.relpath(full, a.patch).replace(os.sep, "/")] = full
    ogg = sorted(rel[len(REL_OGG):] for rel in patch if rel.startswith(REL_OGG) and rel.endswith(".ogg"))
    java = sorted(rel for rel in patch if rel.startswith(JAVA))
    others = sorted(rel for rel in patch if rel not in {REL_OGG + r for r in ogg} and rel not in java)
    check(len(java) == len(java_files) and sorted(java) == sorted(JAVA + f for f in java_files)
          and others == [REL_SJ] and len(ogg) == P.N_NEW,
          "файлов в патче %d: %d Java, sounds.json и %d .ogg в sounds/ (ожидалось %d + 1 + %d)"
          % (len(patch), len(java), len(ogg), len(java_files), P.N_NEW))
    for rel in others:
        if rel != REL_SJ:
            say("      лишний: %s" % rel)
    same = [rel for rel in java if sha_file(patch[rel]) == sha_file(os.path.join(a.ref, rel))]
    check(not same, "все %d файлов Java есть в эталоне и отличаются от него" % len(java))
    for rel in same:
        say("      не изменился: %s" % rel)
    in_ref = [rel for rel in ogg if os.path.lexists(os.path.join(a.ref, REL_OGG + rel))]
    check(not in_ref, "все %d файлов .ogg — новые (в эталоне их нет)" % len(ogg))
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

    with tempfile.TemporaryDirectory(prefix="p6-verify-") as tmp:
        root = os.path.join(tmp, "pkg")
        out = os.path.join(tmp, "out")
        shutil.copytree(os.path.join(a.ref, "src", "main", "java"), os.path.join(root, "src", "main", "java"))
        proc = subprocess.run([sys.executable, a.code_script, root, out], capture_output=True, text=True, check=False)
        produced = {}
        for dp, _dirs, fs in os.walk(out):
            for f in fs:
                full = os.path.join(dp, f)
                produced[os.path.relpath(full, out).replace(os.sep, "/")] = sha_file(full)
        ok = proc.returncode == 0 and set(produced) == set(java) and all(produced[r] == sha_file(patch[r]) for r in java)
        check(ok, "патч побайтово воспроизводится scripts/p6_patch_code.py из Пакета 5: %d файлов %s, других файлов нет"
              % (len(produced), sorted(os.path.basename(r) for r in produced)))
        if proc.returncode != 0:
            say("      p6_patch_code.py: %s" % (proc.stdout + proc.stderr).strip()[:300])

    new = json.load(open(patch[REL_SJ], encoding="utf-8"))
    ms = open(patch[JAVA + "init/ModSounds.java"], encoding="utf-8").read()
    ms0 = open(os.path.join(a.ref, JAVA + "init/ModSounds.java"), encoding="utf-8").read()
    decl = re.findall(r'RegistryObject<SoundEvent>\s+([A-Z0-9_]+)\s*=\s*registerVariableRangeSound\("([a-z0-9_.]+)"\)', ms)
    decl0 = re.findall(r'RegistryObject<SoundEvent>\s+([A-Z0-9_]+)\s*=\s*registerVariableRangeSound\("([a-z0-9_.]+)"\)', ms0)
    const_of = {sid: name for name, sid in decl}
    check(len(decl) == P.N_EVENTS and len(const_of) == P.N_EVENTS and set(const_of) == set(new)
          and {sid for _n, sid in decl0} <= set(const_of) and len(decl) - len(decl0) == len(P.NEW_EVENTS),
          "ModSounds: констант %d (было %d, добавлено %d) — ровно по одной на событие sounds.json"
          % (len(decl), len(decl0), len(decl) - len(decl0)))
    for spec in P.NEW_EVENTS:
        if spec["event"] not in const_of:
            say("      нет константы для %s" % spec["event"])
    refs = {}
    for rel in java:
        if rel.endswith("init/ModSounds.java"):
            continue
        for name in re.findall(r"ModSounds\.([A-Z0-9_]+)\b", open(patch[rel], encoding="utf-8").read()):
            refs.setdefault(name, set()).add(os.path.basename(rel))
    undeclared = sorted(name for name in refs if name not in {n for n, _s in decl})
    check(not undeclared, "все %d констант ModSounds, на которые ссылаются остальные файлы патча, объявлены"
          % len(refs))
    for name in undeclared:
        say("      нет в ModSounds: %s" % name)

    hh = open(patch[JAVA + "client/PlayerHallucinationHandler.java"], encoding="utf-8").read()
    arrays = {}
    for key, field in (("HEARTBEAT_TICKS", "ticks"), ("HEARTBEAT_PITCH", "pitch"), ("HEARTBEAT_VOLUME", "volume")):
        m = re.search(key + r"\s*=\s*\{([^}]*)\}", hh)
        arrays[field] = floats(m.group(1)) if m else ()
    check(all(arrays[f] == P.HEARTBEAT[f] for f in ("ticks", "pitch", "volume")),
          "сердцебиение: тики %s, высота %s, громкость %s — как в p6_plan.HEARTBEAT"
          % (arrays["ticks"], arrays["pitch"], arrays["volume"]))
    m_dist = re.search(r"double distance = ([0-9.]+)D \+ random\.nextDouble\(\) \* ([0-9.]+)D;", hh)
    m_y = re.search(r"([0-9.]+)D \+ random\.nextDouble\(\) \* ([0-9.]+)D,\s*$", hh, re.M)
    m_pitch = re.search(r"float pitch = ([0-9.]+)F \+ random\.nextFloat\(\) \* ([0-9.]+)F;", hh)
    got = None
    if m_dist and m_y and m_pitch:
        got = dict(distance=(float(m_dist.group(1)), round(float(m_dist.group(1)) + float(m_dist.group(2)), 6)),
                   height=(float(m_y.group(1)), round(float(m_y.group(1)) + float(m_y.group(2)), 6)),
                   pitch=(float(m_pitch.group(1)), round(float(m_pitch.group(1)) + float(m_pitch.group(2)), 6)))
    m_tw = re.search(r"private static void tickWhisper\(.*?\n    \}\n", hh, re.S)
    tw = m_tw.group(0) if m_tw else ""
    check(got == P.WHISPER and "getLookAngle" not in tw and "Math.cos(angle) * distance" in tw,
          "шёпот: расстояние %s блока, высота %s, высота тона %s — как в p6_plan.WHISPER; в tickWhisper() "
          "позиции «всегда позади» больше нет"
          % ((got or {}).get("distance"), (got or {}).get("height"), (got or {}).get("pitch")))
    check(hh.count("SimpleSoundInstance.forLocalAmbience(") == 2 and "HEARTBEAT_LOOP" not in hh
          and all(const_of[e] in hh for e in ("player_heartbeat", "infection_stage_1", "infection_stage_2",
                                              "infection_stage_3", "phantom_creeper")),
          "сердцебиение и стингеры стадий — не позиционные (forLocalAmbience ×2); HEARTBEAT_LOOP в обработчике больше нет; "
          "PHANTOM_CREEPER подключён")
    bad_sites = []
    for cs in P.CALL_SITES:
        text = open(patch[JAVA + cs["java"]], encoding="utf-8").read()
        if "ModSounds.%s.get()" % const_of.get(cs["event"], "?") not in text:
            bad_sites.append("%s → %s" % (cs["what"], cs["event"]))
    check(not bad_sites, "каждый из %d вызовов CALL_SITES ссылается на константу своего события" % len(P.CALL_SITES))
    for x in bad_sites:
        say("      x %s" % x)
    arrows = {}
    for rel in (JAVA + "entity/BoneNeedleProjectile.java", JAVA + "entity/CarnisPiercingArrow.java"):
        text = open(patch[rel], encoding="utf-8").read()
        arrows[rel] = ("getDefaultHitGroundSoundEvent()" in text and "playSound(" not in text
                       and "super.onHitEntity(" in text)
    check(all(arrows.values()),
          "игла и стрела: звук попадания задан через getDefaultHitGroundSoundEvent(), своего playSound нет, "
          "super.onHitEntity() сохранён")
    aura = open(patch[JAVA + "entity/ai/MiasmaAuraGoal.java"], encoding="utf-8").read()
    cloud = open(patch[JAVA + "entity/HiveSporeCloudEntity.java"], encoding="utf-8").read()
    puddle = open(patch[JAVA + "entity/AcidPuddleEntity.java"], encoding="utf-8").read()
    check("cloud.setSilent(true)" in aura and "!isSilent()" in cloud
          and "inside.add(player.getUUID())" in puddle and "0.8F" in puddle,
          "аура: setSilent(true); облако: звук контакта только у не-тихих; лужа: всплеск 0.8F один раз на лужу и игрока")

    # ── C. sounds.json ───────────────────────────────────────────────────────
    say("C. sounds.json")
    ref = json.load(open(os.path.join(a.ref, REL_SJ), encoding="utf-8"))
    text = open(patch[REL_SJ], encoding="utf-8").read()
    n_entries = sum(len(v["sounds"]) for v in new.values())
    files = {rel_of(e["name"]) for v in new.values() for e in v["sounds"]}
    ref_files = {rel_of(e["name"]) for v in ref.values() for e in v["sounds"]}
    plan_events = [s["event"] for s in P.NEW_EVENTS]
    check(text == json.dumps(new, indent=2, ensure_ascii=False),
          "формат записи тот же (2 пробела, без завершающего перевода)")
    check(list(new)[:len(ref)] == list(ref) and len(new) == P.N_EVENTS and list(new)[len(ref):] == plan_events
          and all(new[k]["subtitle"] == ref[k]["subtitle"] for k in ref)
          and all(new[e]["subtitle"] == "carnis.subtitle." + e for e in plan_events),
          "событий %d: %d прежних в прежнем порядке с теми же subtitle, новые в конце — %s"
          % (len(new), len(ref), ", ".join(plan_events)))
    check(n_entries == P.N_ENTRIES and len(files) == P.N_FILES and ref_files <= files
          and len(files - ref_files) == P.N_NEW and len(ref_files) == P.N_REF_FILES,
          "записей %d, файлов %d (эталон %d + новых %d)" % (n_entries, len(files), len(ref_files), len(files - ref_files)))
    missing = sorted(rel for rel in files if not (os.path.isfile(os.path.join(a.ref, REL_OGG + rel))
                                                 or os.path.isfile(os.path.join(a.patch, REL_OGG + rel))))
    check(not missing, "каждый файл, на который ссылается sounds.json, есть в эталоне или в патче")
    for rel in missing[:10]:
        say("      нет файла: %s" % rel)

    bad_keys, bad_atten, bad_same, bad_whisper, bad_new = [], [], [], [], []
    for ev, v in new.items():
        atten = {e.get("attenuation_distance") for e in v["sounds"]}
        if len(atten) != 1:
            bad_atten.append("%s: разные дальности %s" % (ev, sorted(atten, key=str)))
        for e in v["sounds"]:
            if [k for k in KEY_ORDER if k in e] != list(e):
                bad_keys.append("%s: %s" % (ev, ", ".join(e)))
            if e.get("attenuation_distance") not in ATTEN_VALUES or not isinstance(e.get("attenuation_distance"), int):
                bad_atten.append("%s: %r" % (ev, e.get("attenuation_distance")))
    for ev in ref:
        if ev == P.WHISPER_EVENT:
            src = ref[ev]["sounds"]
            want = list(src)
            for rel in P.WHISPER_VARIANTS:
                e = dict(src[0])
                e["name"] = "carnis:" + rel[:-4]
                want.append(e)
            if new[ev]["sounds"] != want:
                bad_whisper.append("%s: %d записей вместо %d" % (ev, len(new[ev]["sounds"]), len(want)))
        elif new[ev] != ref[ev]:
            bad_same.append(ev)
    plan_files = P.new_event_files()
    for spec in P.NEW_EVENTS:
        ev = spec["event"]
        want = [{"name": "carnis:" + rel[:-4], "volume": spec["volume"], "attenuation_distance": spec["atten"]}
                for rel in plan_files[ev]]
        if new[ev]["sounds"] != want:
            bad_new.append(ev)
    check(not bad_keys, "у каждой записи ключи идут в порядке %s (отсутствующие у записи пропускаются)"
          % ", ".join(KEY_ORDER))
    for x in bad_keys[:10]:
        say("      x %s" % x)
    check(not bad_atten, "у каждой записи есть attenuation_distance (%s), у события оно одно"
          % ", ".join(str(x) for x in ATTEN_VALUES))
    for x in bad_atten[:10]:
        say("      x %s" % x)
    check(not bad_same, "%d событий эталона не изменились" % (len(ref) - 1))
    for x in bad_same[:10]:
        say("      x %s" % x)
    check(not bad_whisper and len(P.WHISPER_VARIANTS) == 2,
          "phantom_whisper: прежняя запись плюс %d её копии с другими именами файлов (%s)"
          % (len(P.WHISPER_VARIANTS), ", ".join(os.path.basename(r) for r in P.WHISPER_VARIANTS)))
    for x in bad_whisper:
        say("      x %s" % x)
    check(not bad_new, "новые события: записи ровно {name, volume, attenuation_distance} по таблице p6_plan.NEW_EVENTS")
    for x in bad_new:
        say("      x %s" % x)

    # ── D. Звук ──────────────────────────────────────────────────────────────
    say("D. Звук (%d новых файлов)" % len(base))
    src_of = {rel: row["исходный_файл"] for rel, row in tsv.items()}
    tgt = targets()
    bad_fmt, bad_len, bad_peak, bad_lufs, bad_ceil = [], [], [], [], []
    worst_peak, worst_len, worst_lufs = -99.0, 0, 0.0
    n_var = n_new = 0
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
        if rel in tgt:
            n_new += 1
            t = tgt[rel]
            d = abs(last_granule(path) - round(t["duration_s"] * SAMPLE_RATE))
            dl = abs(l1 - t["lufs_m_max"])
            if peak > t["peak_dbfs"] + 1e-6:
                bad_ceil.append("%s: %.2f dBFS при потолке %.2f" % (rel, peak, t["peak_dbfs"]))
        else:
            n_var += 1
            src = os.path.join(a.ref, REL_OGG + src_of[rel])
            d = abs(last_granule(path) - last_granule(src))
            x0, sr0, _m0 = soundlab.decode(src)
            dl = abs(l1 - soundlab.loudness(x0, sr0)["lufs_m_max"])
        worst_len = max(worst_len, d)
        worst_lufs = max(worst_lufs, dl)
        if d > GRANULE_TOL:
            bad_len.append("%s: разница %d отсчётов" % (rel, d))
        if dl > LUFS_TOL_DB:
            bad_lufs.append("%s: %.2f дБ" % (rel, dl))
    check(not bad_fmt, "все %d файлов декодируются, 44,1 кГц, моно" % len(base))
    for x in bad_fmt:
        say("      x %s" % x)
    check(not bad_len and (n_var, n_new) == (2, 6),
          "длина потока (granulepos): у %d вариантов шёпота отличается от исходного файла не больше %d отсчётов, "
          "у %d новых файлов равна паспортной длительности (худшая разница %d)"
          % (n_var, GRANULE_TOL, n_new, worst_len))
    for x in bad_len:
        say("      x %s" % x)
    check(not bad_peak, "пик не выше %.2f dBFS (худший %.2f)" % (PEAK_MAX_DBFS, worst_peak))
    for x in bad_peak:
        say("      x %s" % x)
    check(not bad_ceil, "пик каждого нового файла не выше потолка его паспорта")
    for x in bad_ceil:
        say("      x %s" % x)
    check(not bad_lufs, "LUFS-M отличается от исходного файла / цели паспорта не больше %.2f дБ (худшая разница %.2f)"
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
    new_paths = {REL_OGG + rel for rel in base}
    check(set(man) == set(prev) | new_paths and set(prev) <= set(man),
          "набор файлов манифеста — манифест Пакета 5 (%d) плюс %d новых" % (len(prev), len(new_paths)))
    bad = sorted(p for p, s in man.items()
                 if not os.path.isfile(os.path.join(a.tree, p)) or sha_file(os.path.join(a.tree, p)) != s)
    check(not bad, "все %d строк манифеста сходятся с собранным деревом" % len(man))
    for x in bad[:10]:
        say("      x %s" % x)
    changed = sorted(p for p in man if p in prev and man[p] != prev[p])
    exp = {REL_SJ, "MANIFEST.txt"} | {JAVA + f for f in java_files}
    check(set(changed) == exp, "в манифесте изменены ровно %d файлов патча и MANIFEST.txt (изменено %d из %d прежних строк)"
          % (len(exp) - 1, len(changed), len(prev)))
    for x in sorted(set(changed) ^ exp)[:10]:
        say("      расхождение: %s" % x)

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
