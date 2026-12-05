#!/usr/bin/env python3
"""Список заменённых звуков Пакета 4 для каталога `diff/` поставки.

В Пакете 4 нет текстовых файлов: патч состоит из 276 `.ogg`. Поэтому вместо unified diff
печатается таблица «путь в пакете, sha256 и размер в Пакете 3 и в Пакете 4» — по ней
Интегратор может сверить замену глазами, не распаковывая архив.

Запуск (из каталога поставки):
    python3 scripts/make_diff_list.py --overlay bank_overlay/overlay.json --out diff/ogg_changes.tsv
"""
import argparse
import json
import os
import sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--overlay", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    doc = json.load(open(a.overlay, encoding="utf-8"))
    files = sorted(doc["files"], key=lambda f: f["rel"])
    lines = ["путь_в_пакете\tsha256_Пакета_3\tsha256_Пакета_4\tбайт_Пакета_3\tбайт_Пакета_4"]
    for f in files:
        lines.append("%s\t%s\t%s\t%d\t%d" % (f["rel"], f["source_sha256"], f["new_sha256"], f["source_bytes"], f["new_bytes"]))
    with open(a.out, "w", encoding="utf-8", newline="") as fh:
        fh.write("\n".join(lines) + "\n")
    print("строк: %d (файлов %d); байт %d → %d"
          % (len(lines), len(files), sum(f["source_bytes"] for f in files), sum(f["new_bytes"] for f in files)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
