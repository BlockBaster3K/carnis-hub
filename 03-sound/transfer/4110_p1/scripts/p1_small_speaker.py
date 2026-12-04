#!/usr/bin/env python3
"""Гейт «малый динамик» Пакета 1: потеря на малом динамике не больше 3 дБ у всех файлов.

Модель — та же, что в `03-sound/scripts/soundlab.py` (`translate`): ФВЧ Баттерворта
2-го порядка 150 Гц, потеря Δsmall = LUFS-M(max) − уровень после ФВЧ на самом
громком блоке 400 мс. Дополнительно печатается доля энергии ниже 150 Гц.

Скрипт проходит по всем `.ogg` пакета (не только по 31 файлу Пакета 1) и, если
задан `--p0`, сравнивает с пакетом-предшественником: у изменённых файлов
показывает «было → стало».

Код возврата: 0 — все файлы в пределах; 1 — есть файлы выше предела; 2 — ошибка.

Запуск:
    PATH=/tmp/pkg0/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/p1_small_speaker.py \
        --pkg /tmp/work/p1 --p0 /tmp/work/p0 --limit 3.0 \
        --json reports/small_speaker_p1.json --report reports/gate_small_speaker_p1.txt
"""
import argparse
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
import soundlab  # noqa: E402

REL = "src/main/resources/assets/carnis"


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def bank(pkg):
    root = os.path.join(pkg, REL, "sounds")
    out = {}
    for dp, _dirs, fs in os.walk(root):
        for f in sorted(fs):
            if f.endswith(".ogg"):
                full = os.path.join(dp, f)
                out[os.path.relpath(full, root).replace(os.sep, "/")] = full
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pkg", required=True)
    ap.add_argument("--p0")
    ap.add_argument("--limit", type=float, default=3.0)
    ap.add_argument("--json")
    ap.add_argument("--report")
    a = ap.parse_args()

    files = bank(a.pkg)
    if not files:
        print("ОШИБКА: в пакете нет .ogg (%s)" % a.pkg)
        return 2
    old = bank(a.p0) if a.p0 else {}
    rows, changed = [], []
    for i, (rel, path) in enumerate(sorted(files.items()), 1):
        try:
            m = soundlab.translate(path)
        except Exception as exc:  # noqa: BLE001 — любой сбой декода означает провал гейта
            print("ОШИБКА декода %s: %s" % (rel, exc))
            return 2
        row = {"file": rel, "duration_s": round(m["duration_s"], 3), "lufs_m_max": round(m["lufs_m_max"], 2),
               "l_small": round(m["l_small"], 2), "delta_small_db": round(m["delta_small_db"], 2),
               "energy_below_150_pct": round(m["energy_below_150_pct"], 1)}
        rows.append(row)
        if rel in old and sha(old[rel]) != sha(path):
            o = soundlab.translate(old[rel])
            changed.append((rel, o["delta_small_db"], m["delta_small_db"]))
        if i % 40 == 0:
            print("  … %d из %d" % (i, len(files)), file=sys.stderr)

    over = sorted((r for r in rows if r["delta_small_db"] > a.limit), key=lambda r: -r["delta_small_db"])
    worst = max(rows, key=lambda r: r["delta_small_db"])
    lines = ["Гейт «малый динамик»: Δsmall = LUFS-M(max) − уровень после ФВЧ 150 Гц (2-й порядок), дБ",
             "пакет: %s" % a.pkg,
             "файлов: %d | предел: %.1f дБ | выше предела: %d | худший: %.2f дБ (%s)"
             % (len(rows), a.limit, len(over), worst["delta_small_db"], worst["file"]), ""]
    if over:
        lines.append("ВЫШЕ ПРЕДЕЛА:")
        lines += ["   %-52s Δsmall %5.2f  L(small) %6.2f  <150 Гц %5.1f%%" % (
            r["file"], r["delta_small_db"], r["l_small"], r["energy_below_150_pct"]) for r in over]
        lines.append("")
    if changed:
        lines.append("Изменённые файлы (было → стало):")
        for rel, o, n in sorted(changed, key=lambda t: -t[1]):
            lines.append("   %-52s %5.2f → %5.2f  (%+.2f)" % (rel, o, n, n - o))
        lines.append("")
        before_over = [rel for rel, o, _n in changed if o > a.limit]
        lines.append("изменено файлов: %d | из них было выше предела: %d | стало выше предела: %d"
                     % (len(changed), len(before_over), sum(1 for _r, _o, n in changed if n > a.limit)))
    text = "\n".join(lines) + "\n"
    if a.report:
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write(text)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as fh:
            json.dump({"limit_db": a.limit, "files": rows}, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
    print(text)
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main())
