#!/usr/bin/env python3
"""Независимая проверка патча Пакета 4 по эталону Пакета 3.

Пакет 4 меняет только банк: 276 файлов `.ogg`, ни Java, ни `sounds.json`.
Проверяет то, что не проверяет сборка: состав патча, звук каждого файла,
согласованность оверлея банка и внешнего манифеста пакета. Эталон — распакованный
Пакет 3, патч — `package_patch/` поставки.

  A. Состав: ровно 276 `.ogg` в `assets/carnis/sounds/`; все файлы уже есть
     в эталоне (только замена) и отличаются от него, кроме перечисленных в
     `--unchanged` (файл, чей рецепт не менялся, совпадает с эталоном побайтно);
     набор файлов равен набору, на который ссылается `sounds.json` эталона.
  B. Звук: каждый файл декодируется, 44,1 кГц моно; длина потока (granulepos
     последней страницы Ogg — её и играет клиент) отличается от эталонной не
     больше чем на 1100 отсчётов (0,025 с); пик не выше −1,20 dBFS; LUFS-M
     отличается от эталонной не больше чем на 0,50 дБ.
  C. Оверлей: файлы банка, файлы пакета и исходные sha совпадают с `overlay.json`.
  D. Манифест: набор путей тот же, что в манифесте Пакета 3; все строки сходятся
     с собранным деревом; изменены все звуки, кроме перечисленных в `--unchanged`,
     и `MANIFEST.txt`.

Код возврата: 0 — все проверки пройдены; 1 — есть провалы. Отсутствие numpy или
декодера — провал (fail-closed), а не «не проверено».

Запуск (из каталога поставки):
    PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/verify_patch.py \
        --ref /tmp/work/p3 --patch package_patch --overlay bank_overlay/overlay.json \
        --tree /tmp/work/p4 --manifest project-4.11.0-p4.manifest.txt \
        --prev-manifest ../4110_p3/project-4.11.0-p3.manifest.txt \
        --unchanged item/purifier_loop.ogg \
        --report reports/verify_patch.txt
"""
import argparse
import hashlib
import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))

REL_SJ = "src/main/resources/assets/carnis/sounds.json"
REL_OGG = "src/main/resources/assets/carnis/sounds/"
N_FILES = 276
GRANULE_TOL = 1100       # отсчётов (0,025 с при 44,1 кГц)
PEAK_MAX_DBFS = -1.20
LUFS_TOL_DB = 0.50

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--patch", required=True)
    ap.add_argument("--overlay", required=True)
    ap.add_argument("--tree", required=True)
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--prev-manifest", required=True)
    ap.add_argument("--unchanged", nargs="*", default=[],
                    help="файлы, которые обязаны совпасть с эталоном побайтно (рецепт не менялся)")
    ap.add_argument("--report")
    a = ap.parse_args()

    try:
        import numpy as np
        import soundlab
    except Exception as exc:  # noqa: BLE001
        print("FAIL: нет numpy/soundlab (%s)" % exc)
        return 1

    ov = json.load(open(a.overlay, encoding="utf-8"))
    base = {f["rel"]: f for f in ov["files"]}
    # --unchanged принимает путь и от корня пакета, и от sounds/ — приводим к ключу overlay.json
    unchanged = {rel[len(REL_OGG):] if rel.startswith(REL_OGG) else rel for rel in a.unchanged}

    # ── A. Состав ────────────────────────────────────────────────────────────
    say("A. Состав патча")
    patch = {}
    for dp, _dirs, fs in os.walk(a.patch):
        for f in fs:
            full = os.path.join(dp, f)
            patch[os.path.relpath(full, a.patch).replace(os.sep, "/")] = full
    others = sorted(rel for rel in patch if not (rel.startswith(REL_OGG) and rel.endswith(".ogg")))
    check(len(patch) == N_FILES and not others,
          "файлов в патче %d (ожидалось %d, все — .ogg в sounds/; Java и sounds.json не менялись)"
          % (len(patch), N_FILES))
    for rel in others:
        say("      лишний: %s" % rel)
    missing = [rel for rel in patch if not os.path.isfile(os.path.join(a.ref, rel))]
    check(not missing, "все файлы патча есть в эталоне (только замена)")
    same = [rel for rel in patch if rel not in missing and sha_file(patch[rel]) == sha_file(os.path.join(a.ref, rel))]
    check(unchanged <= set(base), "файлы из --unchanged есть в патче (%d из %d)" % (len(unchanged & set(base)), len(unchanged)))
    same_rel = {rel[len(REL_OGG):] if rel.startswith(REL_OGG) else rel for rel in same}
    unexpected = sorted(same_rel - unchanged)
    check(not unexpected, "все файлы патча отличаются от эталона, кроме перечисленных в --unchanged: "
                          "совпали %d из %d (%s)" % (len(same), len(patch), ", ".join(sorted(same)) or "нет таких"))
    for rel in unexpected:
        say("      не изменился без разрешения: %s" % rel)
    sj = json.load(open(os.path.join(a.ref, REL_SJ), encoding="utf-8"))
    refd = set()
    for ev, v in sj.items():
        for s in v["sounds"]:
            name = s if isinstance(s, str) else s["name"]
            refd.add(REL_OGG + (name.split(":", 1)[1] if ":" in name else name) + ".ogg")   # без префикса carnis:
    check(refd == set(patch), "набор файлов патча равен набору файлов sounds.json эталона (%d событий, %d файлов)"
          % (len(sj), len(refd)))

    # ── B. Звук ──────────────────────────────────────────────────────────────
    say("B. Звук (%d файлов)" % len(base))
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
        d = abs(last_granule(path) - last_granule(os.path.join(a.ref, REL_OGG + rel)))
        worst_len = max(worst_len, d)
        if d > GRANULE_TOL:
            bad_len.append("%s: разница %d отсчётов" % (rel, d))
        peak = 20.0 * np.log10(max(float(np.abs(x).max()), 1e-12))
        worst_peak = max(worst_peak, peak)
        if peak > PEAK_MAX_DBFS + 1e-6:
            bad_peak.append("%s: %.2f dBFS" % (rel, peak))
        try:
            l1 = soundlab.loudness(x, sr)["lufs_m_max"]
            x0, sr0, _m0 = soundlab.decode(os.path.join(a.ref, REL_OGG + rel))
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
    check(not bad_len, "длина потока (granulepos) отличается от эталонной не больше %d отсчётов (худшая разница %d)"
          % (GRANULE_TOL, worst_len))
    for x in bad_len:
        say("      x %s" % x)
    check(not bad_peak, "пик не выше %.2f dBFS (худший %.2f)" % (PEAK_MAX_DBFS, worst_peak))
    for x in bad_peak:
        say("      x %s" % x)
    check(not bad_lufs, "LUFS-M отличается от эталонной не больше %.2f дБ (худшая разница %.2f)"
          % (LUFS_TOL_DB, worst_lufs))
    for x in bad_lufs:
        say("      x %s" % x)

    # ── C. Оверлей ───────────────────────────────────────────────────────────
    say("C. Оверлей банка")
    ov_dir = os.path.dirname(os.path.abspath(a.overlay))
    bad = []
    for rel, f in sorted(base.items()):
        bank = os.path.join(ov_dir, f["root"], rel)
        ref = os.path.join(a.ref, REL_OGG + rel)
        if not os.path.isfile(bank) or sha_file(bank) != f["new_sha256"] or os.path.getsize(bank) != f["new_bytes"]:
            bad.append("%s: файл оверлея" % rel)
        if not os.path.isfile(os.path.join(a.patch, REL_OGG + rel)) or sha_file(os.path.join(a.patch, REL_OGG + rel)) != f["new_sha256"]:
            bad.append("%s: файл пакета" % rel)
        if sha_file(ref) != f["source_sha256"] or os.path.getsize(ref) != f["source_bytes"]:
            bad.append("%s: исходный sha не совпадает с Пакетом 3" % rel)
    check(not bad and len(base) == N_FILES,
          "%d файлов оверлея, %d файлов пакета и исходные sha сходятся с overlay.json" % (len(base), len(base)))
    for x in bad:
        say("      x %s" % x)

    # ── D. Манифест ──────────────────────────────────────────────────────────
    say("D. Внешний манифест пакета")
    man = read_manifest(a.manifest)
    prev = read_manifest(a.prev_manifest)
    check(set(man) == set(prev), "набор файлов манифеста тот же, что в Пакете 3 (%d)" % len(man))
    bad = sorted(p for p, s in man.items()
                 if not os.path.isfile(os.path.join(a.tree, p)) or sha_file(os.path.join(a.tree, p)) != s)
    check(not bad, "все %d строк манифеста сходятся с собранным деревом" % len(man))
    for x in bad[:10]:
        say("      x %s" % x)
    changed = sorted(p for p in man if man[p] != prev.get(p))
    exp = {REL_OGG + rel for rel in base if rel not in unchanged} | {"MANIFEST.txt"}
    check(set(changed) == exp, "в манифесте изменены ровно %d звуков и MANIFEST.txt (изменено %d)"
          % (len(base) - len(unchanged), len(changed)))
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
