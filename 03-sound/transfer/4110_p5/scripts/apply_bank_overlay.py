#!/usr/bin/env python3
"""Наложение Пакета 5 на банк релиза (`03-sound/`) и его манифесты.

Пакет 5 банк не заменяет, а дополняет: 70 файлов вариантов, которых в банке Пакета 4 не было.
Все они кладутся в `sounds/` — и в раскладке тега (144 файла в `sounds/`, 132 в `sounds_380/`),
и в раскладке канона шины (все файлы в `sounds/`). Манифесты приводятся к новому составу:
в `SHA256SUMS_all.txt` и `MANIFEST_ogg.txt` добавляются строки новых файлов; `MANIFEST_canon_144.txt`,
`SHA256SUMS_wave22.txt` и `SHA256SUMS.txt` описывают свои наборы файлов и не меняются.
`MANIFEST.txt` пакета и `sounds.json` — не банк, а пакет: их накладывает `apply_patch.py`.

Fail-closed: новый файл обязан отсутствовать в банке. Если файл уже есть (оверлей уже наложен
или банк меняли), скрипт падает с кодом 1 и не пишет ничего. Ничего не пишется, пока не пройдены
все проверки. Скрипт не идемпотентен: повторный запуск на наложенном банке даёт код 1.

Запуск:
    python3 apply_bank_overlay.py --bank <03-sound> [--dry-run] [--report out.txt]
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
#   add  — строки новых файлов добавляются (в отсортированный по пути манифест)
#   skip — манифест описывает свой набор файлов (канон 144, волна 2), новые файлы в него не входят
ROW_MANIFESTS = (
    ("SHA256SUMS_all.txt", "", "add"),
    ("MANIFEST_canon_144.txt", "sounds/", "skip"),
    ("SHA256SUMS_wave22.txt", "sounds/", "skip"),
    ("SHA256SUMS.txt", "", "skip"),
)
SIZE_MANIFEST = "MANIFEST_ogg.txt"      # «путь | размер»: строки новых файлов добавляются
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
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--report")
    a = ap.parse_args()
    out = []

    def say(line=""):
        print(line)
        out.append(line)

    doc = json.load(open(os.path.join(a.overlay, "overlay.json"), encoding="utf-8"))
    files = doc["files"]
    say("Пакет 5 → банк %s" % a.bank)
    say("файлов в оверлее: %d" % len(files))

    # ── план: проверки без записи ────────────────────────────────────────────
    fails, warns, plan, rows_seen, rows_add = [], [], [], [], []
    names = [n for n, _p, _m in ROW_MANIFESTS] + [SIZE_MANIFEST]
    texts = {n: read(os.path.join(a.bank, n)) for n in names}
    for f in files:
        rel = f["rel"]
        roots = f.get("bank_roots") or [f["root"]]
        if roots != [f["root"]]:
            fails.append("%s: новый файл должен лежать в %s, а не в %s" % (rel, f["root"], ", ".join(roots)))
            continue
        src = os.path.join(a.overlay, f["root"], rel)
        if not os.path.isfile(src) or sha(src) != f["new_sha256"]:
            fails.append("%s: файл оверлея не совпадает с overlay.json" % rel)
            continue
        dst = os.path.join(a.bank, f["root"], rel)
        if os.path.lexists(dst):
            fails.append("%s/%s: файл уже есть в банке (оверлей наложен или банк меняли)" % (f["root"], rel))
            continue
        if f.get("source_sha256") is not None:
            fails.append("%s: source_sha256 должен быть null — файла в банке Пакета 4 нет" % rel)
            continue
        for name, prefix, mode in ROW_MANIFESTS:
            text = texts[name]
            if text is None or mode == "skip":
                continue
            key = prefix + rel
            r = get_row(text, key)
            if r is None:
                rows_add.append((name, key, f["new_sha256"]))
            else:
                rows_seen.append((name, key, f["new_sha256"]))
                if r != f["new_sha256"]:
                    warns.append("%s: строка %s устарела (в манифесте %s…, файл %s…) — будет обновлена"
                                 % (name, key, r[:12], f["new_sha256"][:12]))
        if texts[SIZE_MANIFEST] is not None:
            r = get_size_row(texts[SIZE_MANIFEST], rel)
            if r is None:
                rows_add.append((SIZE_MANIFEST, rel, f["new_bytes"]))
            else:
                rows_seen.append((SIZE_MANIFEST, rel, f["new_bytes"]))
                if r != f["new_bytes"]:
                    warns.append("%s: размер %s в манифесте %d, файл %d — будет обновлён"
                                 % (SIZE_MANIFEST, rel, r, f["new_bytes"]))
        plan.append((f, src, dst))

    for w in warns:
        say("  ! " + w)
    if fails:
        say("ПРОВАЛ — ничего не записано:")
        for x in fails:
            say("  x " + x)
        if a.report:
            open(a.report, "w", encoding="utf-8").write("\n".join(out) + "\n")
        return 1
    if not os.path.isdir(os.path.join(a.bank, "sounds")):
        say("ПРОВАЛ — в банке нет каталога sounds/, ничего не записано")
        if a.report:
            open(a.report, "w", encoding="utf-8").write("\n".join(out) + "\n")
        return 1

    # ── что будет сделано ─────────────────────────────────────────────────────
    say("план: добавить файлов %d (sounds); обновить манифесты: %s"
        % (len(plan), ", ".join(n for n in names if texts[n] is not None) or "—"))
    say("      строк добавить %d, обновить %d%s"
        % (len(rows_add), len(rows_seen),
           "" if not rows_add else " (%s)" % ", ".join(
               "%s — %d" % (n, sum(1 for x in rows_add if x[0] == n)) for n in names if any(x[0] == n for x in rows_add))))
    if a.dry_run:
        say("dry run: ничего не записано")
        if a.report:
            open(a.report, "w", encoding="utf-8").write("\n".join(out) + "\n")
        return 0

    # ── запись ────────────────────────────────────────────────────────────────
    before = {n: texts[n] for n in names}
    for f, src, dst in plan:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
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
    for f, _src, dst in plan:
        if sha(dst) != f["new_sha256"] or os.path.getsize(dst) != f["new_bytes"]:
            bad.append("файл не записан: %s/%s" % (f["root"], f["rel"]))
    for name, key, want in rows_seen + rows_add:
        got = get_size_row(texts[name], key) if name == SIZE_MANIFEST else get_row(texts[name], key)
        if texts[name] is None or got != want:
            bad.append("%s: строка не добавлена (%s)" % (name, key))
    for name in names:  # старые строки манифестов не должны измениться
        if before[name] is None:
            continue
        old_rows = (SIZE_RE.findall(before[name]) if name == SIZE_MANIFEST else ROW_RE.findall(before[name]))
        new_rows = (SIZE_RE.findall(texts[name]) if name == SIZE_MANIFEST else ROW_RE.findall(texts[name]))
        lost = [r for r in old_rows if r not in new_rows]
        if lost:
            bad.append("%s: потеряны строки (%d)" % (name, len(lost)))
    if bad:
        say("ПРОВАЛ ПОСЛЕ ЗАПИСИ:")
        for x in bad:
            say("  x " + x)
        if a.report:
            open(a.report, "w", encoding="utf-8").write("\n".join(out) + "\n")
        return 1
    say("OK: добавлено файлов %d (sounds); строк манифестов добавлено %d, обновлено %d; манифесты: %s"
        % (len(plan), len(rows_add), len(rows_seen), ", ".join(n for n in names if texts[n] is not None) or "—"))
    if a.report:
        open(a.report, "w", encoding="utf-8").write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
