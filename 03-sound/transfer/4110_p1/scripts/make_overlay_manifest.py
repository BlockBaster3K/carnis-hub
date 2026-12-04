#!/usr/bin/env python3
"""Собрать `bank_overlay/overlay.json` — описание оверлея банка для Пакета 1.

Оверлей заменяет в банке релиза 28 файлов канона (`03-sound/sounds/`) и 3 файла
`03-sound/sounds_380/entity/`, кладёт 31 мастер и обновляет 7 записей
`baseline_master.json`. Всё это перечисляется здесь с суммами, чтобы
`apply_bank_overlay.py` мог работать fail-closed: заменяемый файл обязан иметь
`source_sha256`, иначе банк уже меняли.

Запуск (из каталога поставки):
    python3 scripts/make_overlay_manifest.py \
        --bank /tmp/c4110/03-sound --src-bank /tmp/work/p0/src/main/resources/assets/carnis/sounds \
        --pkg-bank /tmp/work/p1/src/main/resources/assets/carnis/sounds --files /tmp/work/files_a.json \
        --overlay bank_overlay --masters masters \
        --old-baseline /tmp/c4110/03-sound/baseline_master.json --new-baseline bank_overlay/baseline_master.json \
        --hub-canon /home/user/carnis-hub/03-sound/sounds --out bank_overlay/overlay.json
"""
import argparse
import hashlib
import json
import os
import sys


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", required=True, help="03-sound банка релиза (куда ложится оверлей)")
    ap.add_argument("--src-bank", required=True, help="банк, из которого собран Пакет 1 (Пакет 0)")
    ap.add_argument("--pkg-bank", required=True, help="банк Пакета 1")
    ap.add_argument("--files", required=True)
    ap.add_argument("--overlay", required=True)
    ap.add_argument("--masters", required=True)
    ap.add_argument("--old-baseline", required=True)
    ap.add_argument("--new-baseline", required=True)
    ap.add_argument("--hub-canon")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    files = []
    for rec in json.load(open(a.files, encoding="utf-8")):
        rel = rec["file"]
        roots = [r for r in ("sounds", "sounds_380") if os.path.isfile(os.path.join(a.bank, r, rel))]
        if len(roots) != 1:
            raise SystemExit("файл должен быть ровно в одном корне банка: %s (%s)" % (rel, roots))
        root = roots[0]
        src = os.path.join(a.src_bank, rel)
        new = os.path.join(a.overlay, root, rel)
        pkg = os.path.join(a.pkg_bank, rel)
        if sha(new) != sha(pkg):
            raise SystemExit("файл оверлея и файл пакета расходятся: " + rel)
        e = {"rel": rel, "root": root,
             "source_sha256": sha(src), "source_bytes": os.path.getsize(src),
             "new_sha256": sha(new), "new_bytes": os.path.getsize(new)}
        if root == "sounds":
            m = os.path.join(a.masters, "sounds_2026-12-03", rel[:-4] + ".flac")
            e["master"] = {"root": "sounds_2026-12-03", "rel": rel[:-4] + ".flac", "sha256": sha(m),
                           "bytes": os.path.getsize(m),
                           "generation": "декод .ogg пакета → операции Пакета 1 → PCM 24 бит (второе поколение кодека)"}
            if a.hub_canon:
                hub = os.path.join(a.hub_canon, rel)
                if os.path.isfile(hub):
                    e["hub_canon_sha256"] = sha(hub)
                    e["hub_canon_differs"] = e["hub_canon_sha256"] != e["source_sha256"]
        else:
            m = os.path.join(a.masters, "sounds_380", rel[:-4] + ".flac")
            old = os.path.join(a.bank, "masters", "sounds_380", rel[:-4] + ".flac")
            if not os.path.isfile(old):
                raise SystemExit("в банке нет прежнего мастера: " + rel)
            e["master"] = {"root": "sounds_380", "rel": rel[:-4] + ".flac", "sha256": sha(m),
                           "bytes": os.path.getsize(m), "source_sha256": sha(old), "source_bytes": os.path.getsize(old),
                           "generation": "PCM-мастер gen_s18.py × подъём уровня (первое поколение кодека)"}
        files.append(e)

    old = {r["file"]: r for r in json.load(open(a.old_baseline, encoding="utf-8"))["files"]}
    new = {r["file"]: r for r in json.load(open(a.new_baseline, encoding="utf-8"))["files"]}
    if set(old) != set(new):
        raise SystemExit("набор записей baseline_master.json изменился")
    p1 = {f["root"] + "/" + f["rel"] for f in files}
    upd = []
    for k in sorted(old):
        if old[k] == new[k]:
            continue
        if k in p1:
            upd.append({"file": k, "kind": "p1"})
        else:
            upd.append({"file": k, "kind": "refresh",
                        "why": "запись устарела до Пакета 1: файл и мастер банка не те, по которым она считалась; "
                               "пересчитана по мастеру банка (см. reports/baseline_extra.txt)"})
    doc = {"schema": "carnis.bank_overlay/1", "package": "4110_p1", "date": "2026-12-03",
           "built_from": "банк project-4.11.0-p0.zip (Пакет 0 поверх тега v4.11.0)",
           "what": "Наложение Пакета 1 на банк релиза: 28 файлов канона 03-sound/sounds/ и 3 файла "
                   "03-sound/sounds_380/entity/, их мастера и записи baseline_master.json.",
           "fail_closed": "apply_bank_overlay.py требует, чтобы sha256 заменяемого файла совпадал с source_sha256; "
                          "иначе файл перечисляется в --accept-source (осознанное принятие чужого исходника).",
           "files": files, "baseline_updates": upd}
    with open(a.out, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    print("файлов в оверлее: %d (канон %d, sounds_380 %d) | записей baseline_master.json к обновлению: %d"
          % (len(files), sum(f["root"] == "sounds" for f in files), sum(f["root"] == "sounds_380" for f in files), len(upd)))
    for u in upd:
        print("   %-7s %s" % (u["kind"], u["file"]))
    if a.hub_canon:
        print("канон шины отличается от исходника Пакета 1:", [f["rel"] for f in files if f.get("hub_canon_differs")])
    return 0


if __name__ == "__main__":
    sys.exit(main())
