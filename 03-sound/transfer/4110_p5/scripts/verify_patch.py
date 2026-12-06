#!/usr/bin/env python3
"""Независимая проверка патча Пакета 5 по эталону Пакета 4.

Пакет 5 меняет `sounds.json` и добавляет 70 файлов вариантов `.ogg`; Java не трогается.
Проверяет то, что не проверяет сборка: состав патча, сам `sounds.json`, звук каждого нового
файла, согласованность оверлея банка и внешнего манифеста пакета. Эталон — распакованный
Пакет 4, патч — `package_patch/` поставки.

  A. Состав: ровно `sounds.json` и 70 `.ogg` в `assets/carnis/sounds/`; ни одного `.ogg`
     нет в эталоне (только новые файлы); набор новых файлов равен набору из `overlay.json`
     и `diff/new_files.tsv`; `sounds.json` отличается от эталона.
  B. `sounds.json`: 213 событий в прежнем порядке с теми же `subtitle`; 644 записи, 346 файлов
     (276 эталона + 70 новых), каждый файл существует; у каждой записи есть
     `attenuation_distance`; у событий с вариацией высоты ровно три записи на файл
     (ниже / как было / выше, симметрично вокруг прежней высоты), у остальных — одна;
     громкости равны прежним, умноженным на множитель `p5_plan.RECAL`.
  C. Звук: каждый новый файл декодируется, 44,1 кГц моно; длина потока (granulepos
     последней страницы Ogg — её и играет клиент) отличается от исходного файла не больше
     чем на 1100 отсчётов (0,025 с); пик не выше −1,20 dBFS; LUFS-M отличается от исходной
     не больше чем на 0,50 дБ.
  D. Оверлей: файлы банка и файлы пакета совпадают с `overlay.json`; `source_sha256` — null;
     в эталоне файлов нет.
  E. Манифест: набор путей — манифест Пакета 4 плюс 70 новых; все строки сходятся с
     собранным деревом; изменены ровно `sounds.json` и `MANIFEST.txt`.

Код возврата: 0 — все проверки пройдены; 1 — есть провалы. Отсутствие numpy или
декодера — провал (fail-closed), а не «не проверено».

Запуск (из каталога поставки):
    PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/verify_patch.py \
        --ref /tmp/work/p4 --patch package_patch --overlay bank_overlay/overlay.json \
        --new-files diff/new_files.tsv --tree /tmp/work/p5 \
        --manifest project-4.11.0-p5.manifest.txt \
        --prev-manifest ../4110_p4/project-4.11.0-p4.manifest.txt \
        --report reports/verify_patch.txt
"""
import argparse
import csv
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
sys.path.insert(0, HERE)

REL_SJ = "src/main/resources/assets/carnis/sounds.json"
REL_OGG = "src/main/resources/assets/carnis/sounds/"
N_NEW = 70
N_EVENTS = 213
N_ENTRIES = 644
N_FILES = 346
N_REF_FILES = 276
GRANULE_TOL = 1100       # отсчётов (0,025 с при 44,1 кГц)
PEAK_MAX_DBFS = -1.20
LUFS_TOL_DB = 0.50
KEY_ORDER = ("name", "volume", "pitch", "stream", "weight", "attenuation_distance")
ATTEN_VALUES = (8, 10, 12, 16, 20, 24, 28, 32)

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--patch", required=True)
    ap.add_argument("--overlay", required=True)
    ap.add_argument("--new-files", required=True)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--prev-manifest", required=True)
    ap.add_argument("--report")
    a = ap.parse_args()

    try:
        import numpy as np
        import soundlab
        import p5_plan
    except Exception as exc:  # noqa: BLE001
        print("FAIL: нет numpy/soundlab/p5_plan (%s)" % exc)
        return 1

    ov = json.load(open(a.overlay, encoding="utf-8"))
    base = {f["rel"]: f for f in ov["files"]}
    src_of = {}
    with open(a.new_files, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            src_of[row["новый_файл"]] = row["исходный_файл"]

    # ── A. Состав ────────────────────────────────────────────────────────────
    say("A. Состав патча")
    patch = {}
    for dp, _dirs, fs in os.walk(a.patch):
        for f in fs:
            full = os.path.join(dp, f)
            patch[os.path.relpath(full, a.patch).replace(os.sep, "/")] = full
    ogg = sorted(rel[len(REL_OGG):] for rel in patch if rel.startswith(REL_OGG) and rel.endswith(".ogg"))
    others = sorted(rel for rel in patch if rel not in {REL_OGG + r for r in ogg})
    check(len(ogg) == N_NEW and others == [REL_SJ],
          "файлов в патче %d: sounds.json и %d .ogg в sounds/ (ожидалось 1 + %d; Java не трогалась)"
          % (len(patch), len(ogg), N_NEW))
    for rel in others:
        if rel != REL_SJ:
            say("      лишний: %s" % rel)
    in_ref = [rel for rel in ogg if os.path.lexists(os.path.join(a.ref, REL_OGG + rel))]
    check(not in_ref, "все %d файлов .ogg — новые (в эталоне их нет)" % len(ogg))
    for rel in in_ref:
        say("      уже есть в эталоне: %s" % rel)
    check(set(ogg) == set(base) == set(src_of) and len(base) == N_NEW,
          "набор новых файлов совпадает с overlay.json и diff/new_files.tsv (%d)" % len(base))
    check(os.path.isfile(patch.get(REL_SJ, "")) and sha_file(patch[REL_SJ]) != sha_file(os.path.join(a.ref, REL_SJ)),
          "sounds.json патча отличается от эталона")

    # ── B. sounds.json ───────────────────────────────────────────────────────
    say("B. sounds.json")
    ref = json.load(open(os.path.join(a.ref, REL_SJ), encoding="utf-8"))
    new = json.load(open(patch[REL_SJ], encoding="utf-8"))
    n_entries = sum(len(v["sounds"]) for v in new.values())
    files = {rel_of(e["name"]) for v in new.values() for e in v["sounds"]}
    ref_files = {rel_of(e["name"]) for v in ref.values() for e in v["sounds"]}
    check(list(new) == list(ref) and len(new) == N_EVENTS and all(new[k]["subtitle"] == ref[k]["subtitle"] for k in ref),
          "событий %d, порядок и subtitle те же, что в эталоне" % len(new))
    check(n_entries == N_ENTRIES and len(files) == N_FILES and ref_files <= files and len(files - ref_files) == N_NEW,
          "записей %d, файлов %d (эталон %d + новых %d)" % (n_entries, len(files), len(ref_files), len(files - ref_files)))
    missing = sorted(rel for rel in files if not (os.path.isfile(os.path.join(a.ref, REL_OGG + rel))
                                                 or os.path.isfile(os.path.join(a.patch, REL_OGG + rel))))
    check(not missing, "каждый файл, на который ссылается sounds.json, есть в эталоне или в патче")
    for rel in missing[:10]:
        say("      нет файла: %s" % rel)

    ref_entry = {}   # (событие, файл) → запись эталона
    for ev, v in ref.items():
        for e in v["sounds"]:
            ref_entry.setdefault((ev, rel_of(e["name"])), e)
    bad_keys, bad_atten, bad_group, bad_pitch, bad_vol = [], [], [], [], []
    n_pitch_events, n_pitch_files = 0, 0
    for ev, v in new.items():
        spread = p5_plan.pitch_spread(ev)
        groups = {}
        for e in v["sounds"]:
            groups.setdefault(rel_of(e["name"]), []).append(e)
            if [k for k in KEY_ORDER if k in e] != list(e):
                bad_keys.append("%s: %s" % (ev, ", ".join(e)))
            if e.get("attenuation_distance") not in ATTEN_VALUES or not isinstance(e.get("attenuation_distance"), int):
                bad_atten.append("%s: %r" % (ev, e.get("attenuation_distance")))
            src = ref_entry.get((ev, src_of.get(rel_of(e["name"]), rel_of(e["name"]))))
            k = p5_plan.RECAL.get(ev, 1.0)
            want = round(float(src.get("volume", 1.0)) * k, 3) if src else None
            if want is None or abs(float(e.get("volume", 1.0)) - want) > 1e-9:
                bad_vol.append("%s/%s: %s вместо %s" % (ev, rel_of(e["name"]), e.get("volume"), want))
        atten = {e["attenuation_distance"] for e in v["sounds"]}
        if len(atten) != 1:
            bad_atten.append("%s: разные дальности %s" % (ev, sorted(atten)))
        if spread:
            n_pitch_events += 1
        for rel, es in groups.items():
            src = ref_entry.get((ev, src_of.get(rel, rel)))
            if src is None:
                bad_group.append("%s/%s: нет исходной записи" % (ev, rel))
                continue
            base_pitch = float(src.get("pitch", 1.0))
            same = all(e.get("stream", False) == src.get("stream", False) and e.get("weight", 1) == src.get("weight", 1)
                       for e in es)
            if not same:
                bad_group.append("%s/%s: stream/weight отличаются от исходной записи" % (ev, rel))
            ps = sorted(float(e.get("pitch", 1.0)) for e in es)
            if spread:
                n_pitch_files += 1
                want = sorted(p5_plan.pitches(base_pitch, spread))
                if len(es) != 3 or any(abs(x - y) > 1e-9 for x, y in zip(ps, want)):
                    bad_pitch.append("%s/%s: %s вместо %s" % (ev, rel, ps, want))
            elif len(es) != 1 or abs(ps[0] - base_pitch) > 1e-9:
                bad_pitch.append("%s/%s: %s вместо %s" % (ev, rel, ps, [base_pitch]))
    check(not bad_keys, "у каждой записи ключи идут в порядке %s (отсутствующие у записи пропускаются)"
          % ", ".join(KEY_ORDER))
    for x in bad_keys[:10]:
        say("      x %s" % x)
    check(not bad_atten, "у каждой записи есть attenuation_distance (%s), у события оно одно"
          % ", ".join(str(x) for x in ATTEN_VALUES))
    for x in bad_atten[:10]:
        say("      x %s" % x)
    check(not bad_group, "stream и weight каждого файла те же, что у исходной записи")
    for x in bad_group[:10]:
        say("      x %s" % x)
    check(not bad_pitch and n_pitch_events == len(p5_plan.pitch_events()),
          "высота: у %d событий по три записи на файл (ниже / как было / выше, %d файлов), у остальных по одной"
          % (n_pitch_events, n_pitch_files))
    for x in bad_pitch[:10]:
        say("      x %s" % x)
    check(not bad_vol, "громкости равны прежним × множитель p5_plan.RECAL (%d событий с множителем)"
          % len(p5_plan.RECAL))
    for x in bad_vol[:10]:
        say("      x %s" % x)

    # ── C. Звук ──────────────────────────────────────────────────────────────
    say("C. Звук (%d новых файлов)" % len(base))
    bad_fmt, bad_len, bad_peak, bad_lufs = [], [], [], []
    worst_peak, worst_len, worst_lufs = -99.0, 0, 0.0
    for rel in sorted(base):
        path = os.path.join(a.patch, REL_OGG + rel)
        try:
            x, sr, _meta = soundlab.decode(path)
        except Exception as exc:  # noqa: BLE001
            bad_fmt.append("%s: не декодируется (%s)" % (rel, exc))
            continue
        if sr != 44100 or x.shape[1] != 1:
            bad_fmt.append("%s: %d Гц, %d каналов" % (rel, sr, x.shape[1]))
        d = abs(last_granule(path) - last_granule(os.path.join(a.ref, REL_OGG + src_of[rel])))
        worst_len = max(worst_len, d)
        if d > GRANULE_TOL:
            bad_len.append("%s: разница %d отсчётов" % (rel, d))
        peak = 20.0 * np.log10(max(float(np.abs(x).max()), 1e-12))
        worst_peak = max(worst_peak, peak)
        if peak > PEAK_MAX_DBFS + 1e-6:
            bad_peak.append("%s: %.2f dBFS" % (rel, peak))
        try:
            l1 = soundlab.loudness(x, sr)["lufs_m_max"]
            x0, sr0, _m0 = soundlab.decode(os.path.join(a.ref, REL_OGG + src_of[rel]))
            l0 = soundlab.loudness(x0, sr0)["lufs_m_max"]
            dl = abs(l1 - l0)
            worst_lufs = max(worst_lufs, dl)
            if dl > LUFS_TOL_DB:
                bad_lufs.append("%s: %.2f → %.2f" % (rel, l0, l1))
        except Exception as exc:  # noqa: BLE001
            bad_lufs.append("%s: не измерить громкость (%s)" % (rel, exc))
    check(not bad_fmt, "все %d файлов декодируются, 44,1 кГц, моно" % len(base))
    for x in bad_fmt:
        say("      x %s" % x)
    check(not bad_len, "длина потока (granulepos) отличается от исходного файла не больше %d отсчётов (худшая разница %d)"
          % (GRANULE_TOL, worst_len))
    for x in bad_len:
        say("      x %s" % x)
    check(not bad_peak, "пик не выше %.2f dBFS (худший %.2f)" % (PEAK_MAX_DBFS, worst_peak))
    for x in bad_peak:
        say("      x %s" % x)
    check(not bad_lufs, "LUFS-M отличается от исходного файла не больше %.2f дБ (худшая разница %.2f)"
          % (LUFS_TOL_DB, worst_lufs))
    for x in bad_lufs:
        say("      x %s" % x)

    # ── D. Оверлей ───────────────────────────────────────────────────────────
    say("D. Оверлей банка")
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
    check(not bad and len(base) == N_NEW and ov.get("package") == "4110_p5",
          "%d файлов оверлея и %d файлов пакета сходятся с overlay.json; в эталоне их нет" % (len(base), len(base)))
    for x in bad:
        say("      x %s" % x)

    # ── E. Манифест ──────────────────────────────────────────────────────────
    say("E. Внешний манифест пакета")
    man = read_manifest(a.manifest)
    prev = read_manifest(a.prev_manifest)
    new_paths = {REL_OGG + rel for rel in base}
    check(set(man) == set(prev) | new_paths and set(prev) <= set(man),
          "набор файлов манифеста — манифест Пакета 4 (%d) плюс %d новых" % (len(prev), len(new_paths)))
    bad = sorted(p for p, s in man.items()
                 if not os.path.isfile(os.path.join(a.tree, p)) or sha_file(os.path.join(a.tree, p)) != s)
    check(not bad, "все %d строк манифеста сходятся с собранным деревом" % len(man))
    for x in bad[:10]:
        say("      x %s" % x)
    changed = sorted(p for p in man if p in prev and man[p] != prev[p])
    exp = {REL_SJ, "MANIFEST.txt"}
    check(set(changed) == exp, "в манифесте изменены ровно sounds.json и MANIFEST.txt (изменено %d из %d прежних строк)"
          % (len(changed), len(prev)))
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
