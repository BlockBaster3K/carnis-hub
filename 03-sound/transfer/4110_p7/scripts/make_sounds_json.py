#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Собрать `sounds.json` Пакета 7 по прежнему (Пакет 6) и записать diff.

Что делает (план — `p7_plan.py`):
  * удаляются 77 событий: 76 из резерва (без вызовов в коде) и `hive.block_place`;
  * в конец добавляются 13 событий: слой охоты `hive.hunt_pulse` и двенадцать событий
    четырёх типов ткани (у каждого один файл в трёх записях с разной высотой).
Остальные 141 событие, их порядок, `subtitle` и громкости не меняются. Файл записывается в том же
формате, что и прежний (отступ 2, без завершающего перевода строки), поэтому в diff видны только
смысловые правки.

Запуск (из каталога поставки):
    python3 scripts/make_sounds_json.py --prev /tmp/work/p7/src/main/resources/assets/carnis/sounds.json \
        --out package_patch/src/main/resources/assets/carnis/sounds.json \
        --diff diff/sounds.json.diff --new-files diff/new_files.tsv --new-files-txt diff/new_files.txt \
        --removed-files diff/removed_files.tsv --removed-files-txt diff/removed_files.txt \
        --new-bank /home/user/carnis-hub/.work/p7/sounds
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import p7_plan as P  # noqa: E402


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def names(body):
    return {e["name"].split(":", 1)[-1] + ".ogg" for e in body["sounds"]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prev", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--diff")
    ap.add_argument("--new-files")
    ap.add_argument("--new-files-txt")
    ap.add_argument("--removed-files")
    ap.add_argument("--removed-files-txt")
    ap.add_argument("--new-bank", help="каталог с собранными файлами Пакета 7 (для sha256 и размеров)")
    a = ap.parse_args()

    raw = open(a.prev, encoding="utf-8").read()
    prev = json.loads(raw)
    new = P.build_sounds_json(prev)
    text = json.dumps(new, indent=2, ensure_ascii=False)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)

    # ── сверка: что изменилось ────────────────────────────────────────────────
    removed = set(P.REMOVED_EVENTS)
    old_entries = sum(len(v["sounds"]) for v in prev.values())
    new_entries = sum(len(v["sounds"]) for v in new.values())
    old_files = {n for v in prev.values() for n in names(v)}
    new_files = {n for v in new.values() for n in names(v)}
    plan_new = set(P.new_files())
    plan_events = [P.HUNT["event"]] + [m["event"] for m in P.MATERIAL_EVENTS]
    gone_events = [ev for ev in prev if ev not in new]
    gone_files = old_files - new_files
    assert set(gone_events) == removed, "удалённые события не совпадают с планом"
    assert list(new)[:len(prev) - len(removed)] == [ev for ev in prev if ev not in removed], \
        "порядок оставшихся событий изменился"
    assert list(new)[len(prev) - len(removed):] == plan_events, "новые события идут не в порядке плана"
    assert new_files - old_files == plan_new, "новые файлы sounds.json не совпадают с планом"
    assert len(gone_files) == P.N_REMOVED_FILES, "файлов удалено %d, ожидалось %d" % (len(gone_files), P.N_REMOVED_FILES)
    assert len(new) == P.N_EVENTS and new_entries == P.N_ENTRIES and len(new_files) == P.N_FILES, \
        "счётчики не совпали: %d событий, %d записей, %d файлов" % (len(new), new_entries, len(new_files))
    # файлы удалённых событий, которые остаются в пакете (их играют новые события)
    kept = {n for ev in removed for n in names(prev[ev])} & new_files
    print("событий: %d → %d (−%d); записей: %d → %d; файлов: %d → %d (+%d, −%d)"
          % (len(prev), len(new), len(removed), old_entries, new_entries, len(old_files), len(new_files),
             len(plan_new), len(gone_files)))
    print("новых событий: %d (%s)" % (len(plan_events), ", ".join(plan_events)))
    print("файлы удалённых событий, оставшиеся в пакете: %d (%s)"
          % (len(kept), ", ".join(sorted(kept))))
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
        for ev, src, rel in P.p7_rows():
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
        lines = ["src/main/resources/assets/carnis/sounds/" + rel for _ev, _src, rel in P.p7_rows()]
        lines += ["src/main/java/com/carnis/mod/" + rel for rel in P.NEW_JAVA_FILES]
        with open(a.new_files_txt, "w", encoding="utf-8", newline="") as fh:
            fh.write("\n".join(lines) + "\n")
        print("список новых файлов: %s (%d строк)" % (a.new_files_txt, len(lines)))

    if a.removed_files or a.removed_files_txt:
        # <корень>/src/main/resources/assets/carnis/sounds.json → корень пакета
        root = os.path.abspath(a.prev)
        for _ in range(6):
            root = os.path.dirname(root)
        rows = ["событие\tфайл\tsha256\tбайт"]
        paths = []
        for ev in P.REMOVED_EVENTS:
            for rel in sorted(names(prev[ev])):
                if rel in new_files:
                    continue        # файл остаётся: его играют новые события
                path = os.path.join(root, "src/main/resources/assets/carnis/sounds", rel)
                if os.path.isfile(path):
                    rows.append("%s\t%s\t%s\t%d" % (ev, rel, sha(path), os.path.getsize(path)))
                else:
                    rows.append("%s\t%s\t-\t-" % (ev, rel))
                paths.append("src/main/resources/assets/carnis/sounds/" + rel)
        assert len(paths) == P.N_REMOVED_FILES, "файлов к удалению %d, ожидалось %d" % (len(paths), P.N_REMOVED_FILES)
        if a.removed_files:
            with open(a.removed_files, "w", encoding="utf-8", newline="") as fh:
                fh.write("\n".join(rows) + "\n")
            print("удаляемые файлы: %s (%d строк, %d байт)"
                  % (a.removed_files, len(rows) - 1, sum(int(r.split("\t")[3]) for r in rows[1:] if not r.endswith("-")))
                  )
        if a.removed_files_txt:
            with open(a.removed_files_txt, "w", encoding="utf-8", newline="") as fh:
                fh.write("\n".join(paths) + "\n")
            print("список удаляемых файлов: %s (%d строк)" % (a.removed_files_txt, len(paths)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
