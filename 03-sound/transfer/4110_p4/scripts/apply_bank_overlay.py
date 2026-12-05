#!/usr/bin/env python3
"""Наложение Пакета 4 на банк релиза (`03-sound/`) и его манифесты.

Банк — поставка, поэтому канон в шине не трогается: скрипт запускает Интегратор
на банке того релиза, куда входит Пакет 4 (на копии `03-sound/` или на месте).
Делает две вещи:

  1. заменяет все 276 файлов банка — каждый там, где он лежит: `sounds/` или
     `sounds_380/` (в теге v4.11.0 голоса заражённых лежат в `sounds_380/`, в каноне
     шины — в `sounds/`; путь записан в `bank_roots` файла в `overlay.json`);
  2. приводит манифесты к новым файлам: `SHA256SUMS_all.txt` и `MANIFEST_ogg.txt`
     (строки обновляются, а если их не было — добавляются), `MANIFEST_canon_144.txt`
     (144 файла канона), `SHA256SUMS_wave22.txt` и `SHA256SUMS.txt` (по 4 файла).
     Манифесты описывают только `sounds/`, поэтому файлы из `sounds_380/` в них не входят.

Мастеров и `baseline_master.json` Пакет 4 не меняет: файлы собраны синтезом из PCM
(первое поколение кодека), банк воспроизводится скриптами `03-sound/scripts/synth/`.

Fail-closed: каждый заменяемый файл обязан иметь sha256 из `overlay.json`
(`source_sha256` — файл банка Пакета 3). Если банк релиза отличается (например,
в шине лежит другая кодировка того же звука), файл перечисляется в
`--accept-source` — это осознанное принятие чужого исходника, и оно печатается
в отчёте. Ничего не пишется, пока не пройдены все проверки.

Запуск:
    python3 apply_bank_overlay.py --bank <03-sound> [--dry-run] [--report out.txt]
        [--accept-source путь/файл.ogg …]
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OVERLAY = os.path.join(HERE, "..", "bank_overlay")

# (файл манифеста, префикс пути, режим)
#   full     — строка обновляется; если её нет — добавляется (файлы Пакета 0 строк не имели)
#   optional — строка может отсутствовать; если есть и устарела — обновляется с предупреждением
#              (строки canon_144 и wave22 в банке релиза устарели ещё до Пакета 3)
ROW_MANIFESTS = (
    ("SHA256SUMS_all.txt", "", "full"),
    ("MANIFEST_canon_144.txt", "sounds/", "optional"),
    ("SHA256SUMS_wave22.txt", "sounds/", "optional"),
    ("SHA256SUMS.txt", "", "optional"),
)
SIZE_MANIFEST = "MANIFEST_ogg.txt"      # «путь | размер»: обновляется, если строки нет — добавляется
ROW_RE = re.compile(r"^[0-9a-f]{64}  (.+)$")
SIZE_RE = re.compile(r"^(.+) \| (\d+)$")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def get_row(text, key):
    m = re.search(r"^([0-9a-f]{64})  %s$" % re.escape(key), text, re.M)
    return m.group(1) if m else None


def set_row(text, key, value):
    pat = re.compile(r"^([0-9a-f]{64})  (%s)$" % re.escape(key), re.M)
    return pat.sub(lambda m: "%s  %s" % (value, m.group(2)), text, count=1) if pat.search(text) else None


def get_size_row(text, key):
    m = re.search(r"^%s \| (\d+)$" % re.escape(key), text, re.M)
    return int(m.group(1)) if m else None


def set_size_row(text, key, value):
    pat = re.compile(r"^(%s) \| \d+$" % re.escape(key), re.M)
    return pat.sub("%s | %d" % (key, value), text, count=1) if pat.search(text) else None


def add_row(text, key, value):
    """Вставить строку `sha256  key` в отсортированный по пути манифест."""
    lines = text.split("\n")
    row = "%s  %s" % (value, key)
    for i, ln in enumerate(lines):
        m = ROW_RE.match(ln)
        if m and m.group(1) > key:
            lines.insert(i, row)
            return "\n".join(lines)
    last = max((i for i, ln in enumerate(lines) if ROW_RE.match(ln)), default=len(lines) - 1)
    lines.insert(last + 1, row)
    return "\n".join(lines)


def add_size_row(text, key, value):
    """Вставить строку `key | size` в отсортированный по пути манифест размеров."""
    lines = text.split("\n")
    row = "%s | %d" % (key, value)
    for i, ln in enumerate(lines):
        m = SIZE_RE.match(ln)
        if m and m.group(1) > key:
            lines.insert(i, row)
            return "\n".join(lines)
    last = max((i for i, ln in enumerate(lines) if SIZE_RE.match(ln)), default=len(lines) - 1)
    lines.insert(last + 1, row)
    return "\n".join(lines)


def read(path):
    return open(path, encoding="utf-8").read() if os.path.isfile(path) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", required=True, help="каталог 03-sound (sounds/, манифесты)")
    ap.add_argument("--overlay", default=DEFAULT_OVERLAY)
    ap.add_argument("--accept-source", nargs="*", default=[])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--report")
    a = ap.parse_args()
    out = []

    def say(line=""):
        print(line)
        out.append(line)

    doc = json.load(open(os.path.join(a.overlay, "overlay.json"), encoding="utf-8"))
    files = doc["files"]
    say("Пакет 4 → банк %s" % a.bank)
    say("файлов в оверлее: %d" % len(files))

    # ── план: проверки без записи ────────────────────────────────────────────
    fails, warns, plan, rows_seen, rows_add = [], [], [], [], []
    n_roots = {}
    names = [n for n, _p, _m in ROW_MANIFESTS] + [SIZE_MANIFEST]
    texts = {n: read(os.path.join(a.bank, n)) for n in names}
    for f in files:
        rel = f["rel"]
        src = os.path.join(a.overlay, f["root"], rel)
        found = [r for r in f.get("bank_roots") or [f["root"]] if os.path.isfile(os.path.join(a.bank, r, rel))]
        if not found:
            fails.append("%s: файла нет в банке (искали в %s)" % (rel, ", ".join(f.get("bank_roots") or [f["root"]])))
            continue
        if len(found) > 1:
            fails.append("%s: файл есть и в %s — непонятно, какой заменять" % (rel, ", и в ".join(found)))
            continue
        root = found[0]
        n_roots[root] = n_roots.get(root, 0) + 1
        dst = os.path.join(a.bank, root, rel)
        if not os.path.isfile(src) or sha(src) != f["new_sha256"]:
            fails.append("%s: файл оверлея не совпадает с overlay.json" % rel)
            continue
        old = sha(dst)
        if old != f["source_sha256"]:
            if rel in a.accept_source:
                warns.append("%s/%s: sha банка %s… не равен исходнику Пакета 3 %s… — принято (--accept-source)"
                             % (root, rel, old[:12], f["source_sha256"][:12]))
            else:
                fails.append("%s/%s: sha банка %s… не равен исходнику Пакета 3 %s… (нужен --accept-source)"
                             % (root, rel, old[:12], f["source_sha256"][:12]))
                continue
        for name, prefix, mode in ROW_MANIFESTS:
            text = texts[name]
            if text is None or root != "sounds":
                continue
            key = prefix + rel
            r = get_row(text, key)
            if r is None:
                if mode == "full":
                    rows_add.append((name, key, f["new_sha256"]))
                continue
            rows_seen.append((name, key, f["new_sha256"]))
            if r != old:
                warns.append("%s: строка %s устарела (в манифесте %s…, файл %s…) — будет обновлена"
                             % (name, key, r[:12], old[:12]))
        if texts[SIZE_MANIFEST] is not None and root == "sounds":
            r = get_size_row(texts[SIZE_MANIFEST], rel)
            if r is None:
                rows_add.append((SIZE_MANIFEST, rel, f["new_bytes"]))
            else:
                rows_seen.append((SIZE_MANIFEST, rel, f["new_bytes"]))
            if r is not None and r != os.path.getsize(dst):
                warns.append("%s: размер %s в манифесте %d, файл %d — будет обновлён"
                             % (SIZE_MANIFEST, rel, r, os.path.getsize(dst)))
        plan.append((f, src, dst, root))

    for w in warns:
        say("  ! " + w)
    if fails:
        say("ПРОВАЛ — ничего не записано:")
        for x in fails:
            say("  x " + x)
        if a.report:
            open(a.report, "w", encoding="utf-8").write("\n".join(out) + "\n")
        return 1

    # ── что будет сделано ─────────────────────────────────────────────────────
    say("план: заменить файлов %d (%s), обновить манифесты: %s"
        % (len(plan), ", ".join("%s — %d" % kv for kv in sorted(n_roots.items())),
           ", ".join(n for n in names if texts[n] is not None) or "—"))
    say("      строк обновить %d, добавить %d%s"
        % (len(rows_seen), len(rows_add),
           "" if not rows_add else " (строк не было: %s)" % ", ".join(
               "%s — %d" % (n, sum(1 for x in rows_add if x[0] == n)) for n in names if any(x[0] == n for x in rows_add))))
    if a.dry_run:
        say("dry run: ничего не записано")
        if a.report:
            open(a.report, "w", encoding="utf-8").write("\n".join(out) + "\n")
        return 0

    # ── запись ────────────────────────────────────────────────────────────────
    for f, src, dst, _root in plan:
        shutil.copyfile(src, dst)
    for name, key, want in rows_seen:
        texts[name] = set_size_row(texts[name], key, want) if name == SIZE_MANIFEST else set_row(texts[name], key, want)
    for name, key, want in rows_add:
        texts[name] = add_size_row(texts[name], key, want) if name == SIZE_MANIFEST else add_row(texts[name], key, want)
    for name in names:
        if texts[name] is not None:
            with open(os.path.join(a.bank, name), "w", encoding="utf-8", newline="") as fh:
                fh.write(texts[name])

    # ── проверка после записи ─────────────────────────────────────────────────
    bad = []
    for f, _src, dst, root in plan:
        if sha(dst) != f["new_sha256"]:
            bad.append("файл не заменён: %s/%s" % (root, f["rel"]))
    for name, key, want in rows_seen + rows_add:
        got = get_size_row(texts[name], key) if name == SIZE_MANIFEST else get_row(texts[name], key)
        if texts[name] is None or got != want:
            bad.append("%s: строка не обновлена (%s)" % (name, key))
    for f, _src, dst, root in plan:
        if root == "sounds" and texts[SIZE_MANIFEST] is not None \
                and get_size_row(texts[SIZE_MANIFEST], f["rel"]) != os.path.getsize(dst):
            bad.append("%s: строка не обновлена (%s)" % (SIZE_MANIFEST, f["rel"]))
    if bad:
        say("ПРОВАЛ ПОСЛЕ ЗАПИСИ:")
        for x in bad:
            say("  x " + x)
        if a.report:
            open(a.report, "w", encoding="utf-8").write("\n".join(out) + "\n")
        return 1
    say("OK: заменено файлов %d (%s); строк манифестов обновлено %d, добавлено %d; манифесты: %s"
        % (len(plan), ", ".join("%s — %d" % kv for kv in sorted(n_roots.items())),
           len(rows_seen), len(rows_add), ", ".join(n for n in names if texts[n] is not None) or "—"))
    if a.report:
        open(a.report, "w", encoding="utf-8").write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
