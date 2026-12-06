#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Собрать `sounds.json` Пакета 5 по прежнему (Пакет 2) и записать diff.

Что делает с каждым событием (план — `p5_plan.py`):
  * добавляет записи вариантов (70 файлов) с теми же `volume` / `stream` / `weight`, что у исходной записи;
  * у событий с вариацией высоты повторяет каждую запись трижды: ниже / как было / выше;
  * добавляет `attenuation_distance` в каждую запись.
`subtitle`, порядок событий, порядок ключей и громкости не меняются. Файл записывается в том же
формате, что и прежний (отступ 2, без завершающего перевода строки), поэтому в diff видны только
смысловые правки.

Запуск (из каталога поставки):
    python3 scripts/make_sounds_json.py --prev /tmp/work/p4/src/main/resources/assets/carnis/sounds.json \
        --out package_patch/src/main/resources/assets/carnis/sounds.json \
        --diff diff/sounds.json.diff --new-files diff/new_files.tsv --new-bank /home/user/carnis-hub/.work/p5/sounds
"""
import argparse
import difflib
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p5_plan as P  # noqa: E402


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prev", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--diff")
    ap.add_argument("--new-files")
    ap.add_argument("--new-bank", help="каталог с собранными вариантами (для sha256 и размеров в new_files.tsv)")
    ap.add_argument("--no-volume-fix", action="store_true",
                    help="собрать без перекалибровки громкости (вход для recalibrate.py)")
    a = ap.parse_args()

    raw = open(a.prev, encoding="utf-8").read()
    prev = json.loads(raw)
    new = P.build_sounds_json(prev, volume_fix=not a.no_volume_fix)
    text = json.dumps(new, indent=2, ensure_ascii=False)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)

    # ── сверка: что изменилось ────────────────────────────────────────────────
    old_entries = sum(len(v["sounds"]) for v in prev.values())
    new_entries = sum(len(v["sounds"]) for v in new.values())
    old_files = {P._entry_name(e) for v in prev.values() for e in v["sounds"]}
    new_files = {P._entry_name(e) for v in new.values() for e in v["sounds"]}
    plan_new = {new_rel for _ev, _src, new_rel in P.variant_rows()}
    assert set(new) == set(prev), "набор событий изменился"
    assert new_files - old_files == plan_new, "новые файлы sounds.json не совпадают с планом вариантов"
    assert old_files <= new_files, "файлы прежнего sounds.json потеряны"
    n_pitch = sum(1 for ev in new if P.pitch_spread(ev))
    n_atten = sum(1 for v in new.values() for e in v["sounds"] if "attenuation_distance" in e)
    print("событий: %d; записей: %d → %d; файлов: %d → %d (+%d вариантов)"
          % (len(new), old_entries, new_entries, len(old_files), len(new_files), len(plan_new)))
    print("событий с вариацией высоты: %d; записей с attenuation_distance: %d из %d"
          % (n_pitch, n_atten, new_entries))
    n_recal = sum(1 for ev in new if P.RECAL.get(ev, 1.0) != 1.0) if not a.no_volume_fix else 0
    print("событий с перекалиброванной громкостью: %d" % n_recal)
    print("записано: %s (%d байт)" % (a.out, len(text.encode("utf-8"))))

    if a.diff:
        # настоящий unified diff — его можно читать и накладывать обычным `patch`
        p = subprocess.run(["diff", "-u", "--label", "a/src/main/resources/assets/carnis/sounds.json",
                            "--label", "b/src/main/resources/assets/carnis/sounds.json", a.prev, a.out],
                           capture_output=True, text=True)
        if p.returncode not in (0, 1):
            print("diff не отработал:", p.stderr[:300])
            return 1
        os.makedirs(os.path.dirname(os.path.abspath(a.diff)), exist_ok=True)
        with open(a.diff, "w", encoding="utf-8", newline="") as fh:
            fh.write(p.stdout)
        plus = sum(1 for ln in p.stdout.split("\n") if ln.startswith("+") and not ln.startswith("+++"))
        minus = sum(1 for ln in p.stdout.split("\n") if ln.startswith("-") and not ln.startswith("---"))
        print("diff: %s (+%d / −%d строк)" % (a.diff, plus, minus))

    if a.new_files:
        rows = ["событие\tисходный_файл\tновый_файл\tsha256\tбайт"]
        for ev, src, new_rel in P.variant_rows():
            path = os.path.join(a.new_bank, new_rel) if a.new_bank else None
            if path and os.path.isfile(path):
                rows.append("%s\t%s\t%s\t%s\t%d" % (ev, src, new_rel, sha(path), os.path.getsize(path)))
            else:
                rows.append("%s\t%s\t%s\t-\t-" % (ev, src, new_rel))
        os.makedirs(os.path.dirname(os.path.abspath(a.new_files)), exist_ok=True)
        with open(a.new_files, "w", encoding="utf-8", newline="") as fh:
            fh.write("\n".join(rows) + "\n")
        print("новые файлы: %s (%d строк)" % (a.new_files, len(rows) - 1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
