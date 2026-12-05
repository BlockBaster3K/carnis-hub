#!/usr/bin/env python3
"""Собрать `bank_overlay/overlay.json` — описание оверлея банка для Пакета 4.

Пакет 4 заменяет весь банк канона: 276 файлов `03-sound/sounds/`. Мастеров и
записей `baseline_master.json` в оверлее нет: файлы собраны синтезом из PCM
(первое поколение кодека), а банк целиком воспроизводится скриптами
`03-sound/scripts/synth/` (кодирование с `+bitexact`, sha256 совпадают).

Всё перечисляется здесь с суммами, чтобы `apply_bank_overlay.py` мог работать
fail-closed: заменяемый файл обязан иметь `source_sha256`, иначе банк уже меняли.

Запуск (из каталога поставки):
    python3 scripts/make_overlay_manifest.py \
        --src-bank /home/user/carnis-hub/.work/p3_iter3/sounds \
        --new-bank /home/user/carnis-hub/03-sound/sounds \
        --overlay bank_overlay --out bank_overlay/overlay.json
"""
import argparse
import hashlib
import json
import os
import sys

DATE = "2026-12-05"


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
    ap.add_argument("--src-bank", required=True, help="банк Пакета 3 (файлы, которые заменяются)")
    ap.add_argument("--new-bank", required=True, help="банк Пакета 4 (канон шины 03-sound/sounds)")
    ap.add_argument("--overlay", required=True, help="каталог bank_overlay поставки")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    rels = scan(os.path.join(a.overlay, "sounds"))
    if not rels:
        raise SystemExit("в оверлее нет файлов sounds/")
    if set(rels) != set(scan(a.src_bank)):
        raise SystemExit("набор файлов оверлея и банка Пакета 3 расходится")
    files = []
    for rel in rels:
        src = os.path.join(a.src_bank, rel)
        new = os.path.join(a.overlay, "sounds", rel)
        pkg = os.path.join(a.new_bank, rel)
        if not os.path.isfile(pkg) or sha(new) != sha(pkg):
            raise SystemExit("файл оверлея и файл канона расходятся: " + rel)
        # root — раскладка внутри каталога оверлея; bank_roots — где файл может лежать в банке
        # (в теге v4.11.0 голоса заражённых лежат в sounds_380/, в каноне шины — в sounds/)
        files.append({"rel": rel, "root": "sounds", "bank_roots": ["sounds", "sounds_380"],
                      "source_sha256": sha(src), "source_bytes": os.path.getsize(src),
                      "new_sha256": sha(new), "new_bytes": os.path.getsize(new)})
    doc = {"schema": "carnis.bank_overlay/1", "package": "4110_p4", "date": DATE,
           "built_from": "банк project-4.11.0-p3.zip (Пакеты 0–3 поверх тега v4.11.0)",
           "what": "Наложение Пакета 4 на банк релиза: все 276 файлов заменяются файлами нового синтеза "
                   "там, где они лежат (sounds/ или sounds_380/). Мастера и baseline_master.json не меняются.",
           "fail_closed": "apply_bank_overlay.py требует, чтобы sha256 заменяемого файла совпадал с source_sha256; "
                          "иначе файл перечисляется в --accept-source (осознанное принятие чужого исходника).",
           "masters": "нет: файлы собраны синтезом из PCM (первое поколение кодека); банк воспроизводится "
                      "скриптами 03-sound/scripts/synth/ — full_build.sh даёт те же sha256",
           "files": files}
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print("файлов в оверлее: %d | сумма исходников %d байт → новых %d байт"
          % (len(files), sum(f["source_bytes"] for f in files), sum(f["new_bytes"] for f in files)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
