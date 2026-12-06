#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Собрать `sounds.json` Пакета 6 по прежнему (Пакет 5) и записать diff.

Что делает (план — `p6_plan.py`):
  * `phantom_whisper` получает две записи вариантов — копии исходной записи с другим именем файла;
  * в конец добавляются пять новых событий: `player_heartbeat`, `infection_stage_1…3`, `spore_puff`.
Остальные 212 событий, их порядок, `subtitle` и громкости не меняются. Файл записывается в том же
формате, что и прежний (отступ 2, без завершающего перевода строки), поэтому в diff видны только
смысловые правки.

Запуск (из каталога поставки):
    python3 scripts/make_sounds_json.py --prev /tmp/work/p5/src/main/resources/assets/carnis/sounds.json \
        --out package_patch/src/main/resources/assets/carnis/sounds.json \
        --diff diff/sounds.json.diff --new-files diff/new_files.tsv --new-files-txt diff/new_files.txt \
        --new-bank /home/user/carnis-hub/.work/p6/sounds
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
import p6_plan as P  # noqa: E402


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
    ap.add_argument("--new-files-txt")
    ap.add_argument("--new-bank", help="каталог с собранными файлами Пакета 6 (для sha256 и размеров)")
    a = ap.parse_args()

    raw = open(a.prev, encoding="utf-8").read()
    prev = json.loads(raw)
    new = P.build_sounds_json(prev)
    text = json.dumps(new, indent=2, ensure_ascii=False)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)

    # ── сверка: что изменилось ────────────────────────────────────────────────
    old_entries = sum(len(v["sounds"]) for v in prev.values())
    new_entries = sum(len(v["sounds"]) for v in new.values())
    old_files = {P._ordered(e)["name"].split(":", 1)[-1] + ".ogg" for v in prev.values() for e in v["sounds"]}
    new_files = {e["name"].split(":", 1)[-1] + ".ogg" for v in new.values() for e in v["sounds"]}
    plan_new = {rel for _ev, _src, rel in P.p6_rows()}
    plan_events = [s["event"] for s in P.NEW_EVENTS]
    assert list(new)[:len(prev)] == list(prev), "порядок прежних событий изменился"
    assert list(new)[len(prev):] == plan_events, "новые события идут не в порядке плана"
    assert new_files - old_files == plan_new, "новые файлы sounds.json не совпадают с планом"
    assert old_files <= new_files, "файлы прежнего sounds.json потеряны"
    changed = [ev for ev in prev if new[ev] != prev[ev]]
    print("событий: %d → %d; записей: %d → %d; файлов: %d → %d (+%d)"
          % (len(prev), len(new), old_entries, new_entries, len(old_files), len(new_files), len(plan_new)))
    print("изменено прежних событий: %d (%s); новых событий: %d (%s)"
          % (len(changed), ", ".join(changed), len(plan_events), ", ".join(plan_events)))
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
        for ev, src, rel in P.p6_rows():
            path = os.path.join(a.new_bank, rel) if a.new_bank else None
            if path and os.path.isfile(path):
                rows.append("%s\t%s\t%s\t%s\t%d" % (ev, src, rel, sha(path), os.path.getsize(path)))
            else:
                rows.append("%s\t%s\t%s\t-\t-" % (ev, src, rel))
        os.makedirs(os.path.dirname(os.path.abspath(a.new_files)), exist_ok=True)
        with open(a.new_files, "w", encoding="utf-8", newline="") as fh:
            fh.write("\n".join(rows) + "\n")
        print("новые файлы: %s (%d строк)" % (a.new_files, len(rows) - 1))
    if a.new_files_txt:
        # список путей от корня пакета — для apply_patch.py --expect-new
        lines = ["src/main/resources/assets/carnis/sounds/" + rel for _ev, _src, rel in P.p6_rows()]
        with open(a.new_files_txt, "w", encoding="utf-8", newline="") as fh:
            fh.write("\n".join(lines) + "\n")
        print("список новых файлов: %s (%d строк)" % (a.new_files_txt, len(lines)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
