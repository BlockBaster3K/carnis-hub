#!/usr/bin/env python3
"""Собрать `bank_overlay/overlay.json` — описание оверлея банка для Пакета 5.

Пакет 5 банк не заменяет, а дополняет: 70 файлов вариантов, которых в банке Пакета 4 не было.
Мастеров и записей `baseline_master.json` в оверлее нет: файлы собраны синтезом из PCM
(первое поколение кодека) и воспроизводятся `03-sound/scripts/synth/build.py --variants-only`
(кодирование с `+bitexact`, sha256 совпадают).

Всё перечисляется здесь с суммами, чтобы `apply_bank_overlay.py` мог работать fail-closed:
нового файла в банке быть не должно. У новых файлов `source_sha256` и `source_bytes` — null.

Запуск (из каталога поставки):
    python3 scripts/make_overlay_manifest.py \
        --src-bank /home/user/carnis-hub/03-sound/sounds \
        --patch package_patch --new-files diff/new_files.tsv \
        --overlay bank_overlay --out bank_overlay/overlay.json
"""
import argparse
import csv
import hashlib
import json
import os
import sys

DATE = "2026-12-06"  # часы стенда (UTC)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(root):
    out = []
    for dp, _dirs, fs in os.walk(root):
        for f in fs:
            if f.endswith(".ogg"):
                out.append(os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/"))
    return sorted(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src-bank", required=True, help="банк Пакета 4 (канон шины 03-sound/sounds)")
    ap.add_argument("--patch", required=True, help="каталог package_patch поставки")
    ap.add_argument("--new-files", required=True, help="diff/new_files.tsv (новые файлы со sha256 и размером)")
    ap.add_argument("--overlay", required=True, help="каталог bank_overlay поставки")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    rels = scan(os.path.join(a.overlay, "sounds"))
    if not rels:
        raise SystemExit("в оверлее нет файлов sounds/")
    already = [rel for rel in rels if os.path.lexists(os.path.join(a.src_bank, rel))]
    if already:
        raise SystemExit("файлы уже есть в банке Пакета 4: %s" % already)
    table = {}
    with open(a.new_files, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh, delimiter="\t"):
            table[row["новый_файл"]] = (row["sha256"], int(row["байт"]))
    if set(rels) != set(table):
        raise SystemExit("набор файлов оверлея и diff/new_files.tsv расходится: %s"
                         % sorted(set(rels) ^ set(table)))
    files = []
    for rel in rels:
        new = os.path.join(a.overlay, "sounds", rel)
        pkg = os.path.join(a.patch, "src", "main", "resources", "assets", "carnis", "sounds", rel)
        if not os.path.isfile(pkg) or sha(new) != sha(pkg):
            raise SystemExit("файл оверлея и файл пакета расходятся: " + rel)
        h, size = sha(new), os.path.getsize(new)
        if (h, size) != table[rel]:
            raise SystemExit("файл оверлея и строка diff/new_files.tsv расходятся: " + rel)
        # root — раскладка внутри каталога оверлея; bank_roots — куда файл кладётся в банке
        # (новые файлы идут в sounds/ и в раскладке тега, и в раскладке канона шины)
        files.append({"rel": rel, "root": "sounds", "bank_roots": ["sounds"],
                      "source_sha256": None, "source_bytes": None,
                      "new_sha256": h, "new_bytes": size})
    doc = {"schema": "carnis.bank_overlay/1", "package": "4110_p5", "date": DATE,
           "built_from": "банк project-4.11.0-p4.zip (Пакеты 0–4 поверх тега v4.11.0)",
           "what": "Наложение Пакета 5 на банк релиза: 70 файлов вариантов добавляются в sounds/. "
                   "Файлы банка Пакета 4 не меняются. Мастера и baseline_master.json не меняются.",
           "fail_closed": "apply_bank_overlay.py требует, чтобы нового файла не было в банке; "
                          "иначе код 1 и ничего не записано. source_sha256 у новых файлов — null.",
           "masters": "нет: файлы собраны синтезом из PCM (первое поколение кодека); варианты воспроизводятся "
                      "скриптами 03-sound/scripts/synth/ — build.py --variants-only даёт те же sha256",
           "files": files}
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print("файлов в оверлее: %d | сумма новых файлов %d байт"
          % (len(files), sum(f["new_bytes"] for f in files)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
