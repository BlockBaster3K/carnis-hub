#!/usr/bin/env python3
"""Наложение Пакета 1 на банк релиза (`03-sound/`) и его манифесты.

Банк и мастера — поставка, поэтому канон в шине не трогается: скрипт запускает
Интегратор на банке того релиза, куда входит Пакет 1 (на копии `03-sound/` или
на месте). Делает пять вещей:

  1. заменяет 28 файлов `03-sound/sounds/` и 3 файла `03-sound/sounds_380/entity/`;
  2. обновляет строки `MANIFEST_canon_144.txt`, `SHA256SUMS_all.txt`, `MANIFEST_ogg.txt`;
  3. заменяет 3 мастера `masters/sounds_380/entity/` (PCM-мастер × подъём уровня)
     и кладёт 28 мастеров канона в `masters/sounds_2026-12-03/`;
  4. обновляет записи `baseline_master.json` (6 файлов Пакета 1 + 1 запись,
     устаревшая ещё в теге; `--keep-stale` её не трогает);
  5. приводит `masters/SHA256SUMS.txt` к фактическим суммам.

Fail-closed: каждый заменяемый файл обязан иметь sha256 из `overlay.json`
(`source_sha256` — тот файл, из которого собран Пакет 1). Если банк релиза
отличается (например, в шине лежит другая кодировка того же звука), файл
перечисляется в `--accept-source` — это осознанное принятие чужого исходника,
и оно печатается в отчёте. Ничего не пишется, пока не пройдены все проверки.

Запуск:
    python3 apply_bank_overlay.py --bank <03-sound> [--dry-run] [--report out.txt]
        [--accept-source путь/файл.ogg …] [--keep-stale]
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
DEFAULT_MASTERS = os.path.join(HERE, "..", "masters")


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


def read(path):
    return open(path, encoding="utf-8").read() if os.path.isfile(path) else None


def dump_like(raw, orig, new):
    """Сериализовать `new` в том же виде, в каком лежит файл банка (`orig`):
    у `baseline_master.json` тега это `indent=1` без завершающего перевода строки.
    Формат проверяется побайтовым round-trip; не совпал — файл не трогаем."""
    for ind in (1, 2, 4, None):
        for nl in ("", "\n"):
            if json.dumps(orig, ensure_ascii=False, indent=ind) + nl == raw:
                return json.dumps(new, ensure_ascii=False, indent=ind) + nl
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bank", required=True, help="каталог 03-sound (sounds/, sounds_380/, masters/, манифесты)")
    ap.add_argument("--overlay", default=DEFAULT_OVERLAY)
    ap.add_argument("--masters", default=DEFAULT_MASTERS)
    ap.add_argument("--accept-source", nargs="*", default=[])
    ap.add_argument("--keep-stale", action="store_true",
                    help="не пересчитывать запись baseline_master.json, устаревшую ещё в теге "
                         "(sounds/hive/hive_spread_01_creep.ogg)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--report")
    a = ap.parse_args()
    out = []

    def say(line=""):
        print(line)
        out.append(line)

    doc = json.load(open(os.path.join(a.overlay, "overlay.json"), encoding="utf-8"))
    files = doc["files"]
    say("Пакет 1 → банк %s" % a.bank)
    say("файлов в оверлее: %d (канон %d, sounds_380 %d)"
        % (len(files), sum(f["root"] == "sounds" for f in files), sum(f["root"] == "sounds_380" for f in files)))

    # ── план: проверки без записи ────────────────────────────────────────────
    fails, warns, plan = [], [], []
    texts = {n: read(os.path.join(a.bank, n)) for n in
             ("MANIFEST_canon_144.txt", "SHA256SUMS_all.txt", "MANIFEST_ogg.txt")}
    for f in files:
        rel, root = f["rel"], f["root"]
        dst = os.path.join(a.bank, root, rel)
        src = os.path.join(a.overlay, root, rel)
        if not os.path.isfile(dst):
            fails.append("%s/%s: файла нет в банке" % (root, rel))
            continue
        if not os.path.isfile(src) or sha(src) != f["new_sha256"]:
            fails.append("%s/%s: файл оверлея не совпадает с overlay.json" % (root, rel))
            continue
        old = sha(dst)
        if old != f["source_sha256"]:
            if rel in a.accept_source:
                warns.append("%s/%s: sha банка %s… не равен исходнику Пакета 1 %s… — принято (--accept-source)"
                             % (root, rel, old[:12], f["source_sha256"][:12]))
            else:
                fails.append("%s/%s: sha банка %s… не равен исходнику Пакета 1 %s… (нужен --accept-source)"
                             % (root, rel, old[:12], f["source_sha256"][:12]))
                continue
        if root == "sounds":
            if texts["MANIFEST_canon_144.txt"] is not None:
                row = get_row(texts["MANIFEST_canon_144.txt"], "sounds/" + rel)
                if row != old:
                    fails.append("MANIFEST_canon_144.txt: строка sounds/%s = %s…, а файл %s… — банк меняли вне манифеста"
                                 % (rel, (row or "нет")[:12], old[:12]))
                    continue
            if texts["SHA256SUMS_all.txt"] is not None:
                r = get_row(texts["SHA256SUMS_all.txt"], rel)
                if r is None:
                    fails.append("SHA256SUMS_all.txt: нет строки %s" % rel)
                    continue
                if r != old:
                    warns.append("SHA256SUMS_all.txt: строка %s устарела (в манифесте %s…, файл %s…) — будет обновлена"
                                 % (rel, r[:12], old[:12]))
            if texts["MANIFEST_ogg.txt"] is not None:
                r = get_size_row(texts["MANIFEST_ogg.txt"], rel)
                if r is None:
                    fails.append("MANIFEST_ogg.txt: нет строки %s" % rel)
                    continue
                if r != os.path.getsize(dst):
                    warns.append("MANIFEST_ogg.txt: размер %s в манифесте %d, файл %d — будет обновлён"
                                 % (rel, r, os.path.getsize(dst)))
        # мастер
        m = f["master"]
        msrc = os.path.join(a.masters, m["root"], m["rel"])
        if not os.path.isfile(msrc) or sha(msrc) != m["sha256"]:
            fails.append("мастер %s/%s: файла нет или он не совпадает с overlay.json" % (m["root"], m["rel"]))
            continue
        mdst = os.path.join(a.bank, "masters", m["root"], m["rel"])
        if m["root"] == "sounds_380":
            if not os.path.isfile(mdst) or sha(mdst) != m["source_sha256"]:
                fails.append("мастер masters/sounds_380/%s: в банке не тот мастер, из которого собран Пакет 1" % m["rel"])
                continue
        elif os.path.isfile(mdst):
            fails.append("мастер masters/%s/%s уже есть в банке" % (m["root"], m["rel"]))
            continue
        plan.append((f, src, dst, msrc, mdst))

    # baseline_master.json: обновляются только перечисленные в overlay.json записи
    bm_path = os.path.join(a.bank, "baseline_master.json")
    bm_new, bm_checks, kept = None, [], []
    upd = {u["file"]: u for u in doc.get("baseline_updates", [])}
    if upd:
        if not os.path.isfile(bm_path):
            fails.append("baseline_master.json: файла нет, а оверлей обновляет его записи")
        else:
            raw = read(bm_path)
            old_doc = json.loads(raw)
            new_doc = json.load(open(os.path.join(a.overlay, "baseline_master.json"), encoding="utf-8"))
            o = {r["file"]: r for r in old_doc["files"]}
            n = {r["file"]: r for r in new_doc["files"]}
            p1_keys = {f["root"] + "/" + f["rel"] for f in files}
            if set(o) != set(n):
                fails.append("baseline_master.json: набор записей отличается от банка")
            keep = set()
            for k in sorted(set(o) & set(n)):
                if o[k] == n[k]:
                    if k in upd:
                        fails.append("baseline_master.json: запись %s помечена к обновлению, но от банка не отличается" % k)
                    continue
                if k not in upd:
                    fails.append("baseline_master.json: запись %s отличается от банка, хотя оверлей её не меняет" % k)
                    continue
                kind = upd[k]["kind"]
                if kind == "p1":
                    if k not in p1_keys:
                        fails.append("baseline_master.json: запись %s помечена как файл Пакета 1, но такого файла в оверлее нет" % k)
                elif kind == "refresh":
                    if a.keep_stale:
                        keep.add(k)
                        kept.append(k)
                        continue
                    p = os.path.join(a.bank, k)
                    if not os.path.isfile(p) or sha(p) != n[k]["file_sha256"] or os.path.getsize(p) != n[k]["file_size"]:
                        fails.append("baseline_master.json: запись %s пересчитана не для того файла, что лежит в банке" % k)
                else:
                    fails.append("baseline_master.json: неизвестный вид обновления %r (%s)" % (kind, k))
            if not fails:
                out_doc = dict(new_doc)
                out_doc["files"] = [n[r["file"]] if r["file"] in upd and r["file"] not in keep else o[r["file"]]
                                    for r in old_doc["files"]]
                if keep:
                    out_doc["p1_update"] = ("2026-12-03, Пакет 1: обновлены %d записей файлов Пакета 1; %s оставлены "
                                            "прежними (--keep-stale)" % (len(upd) - len(keep), ", ".join(sorted(keep))))
                bm_new = dump_like(raw, old_doc, out_doc)
                if bm_new is None:
                    fails.append("baseline_master.json: формат файла не распознан (round-trip не совпал) — файл не трогаю")
                bm_checks = [(k, n[k]) for k in sorted(upd) if k not in keep]

    for w in warns:
        say("  ! " + w)
    for k in kept:
        say("  · запись %s оставлена прежней (--keep-stale)" % k)
    if fails:
        say("ПРОВАЛ — ничего не записано:")
        for x in fails:
            say("  x " + x)
        if a.report:
            open(a.report, "w", encoding="utf-8").write("\n".join(out) + "\n")
        return 1

    # ── что будет сделано ─────────────────────────────────────────────────────
    say("план: заменить файлов %d, мастеров %d (из них заменят прежние %d), обновить манифесты: %s"
        % (len(plan), len(plan), sum(1 for f, _s, _d, _ms, _md in plan if f["master"]["root"] == "sounds_380"),
           ", ".join(n for n, t in texts.items() if t is not None) + (", baseline_master.json" if bm_new else "")))
    if bm_checks:
        say("      записи baseline_master.json: %s" % ", ".join(
            "%s (%s)" % (k, upd[k]["kind"]) for k, _r in bm_checks))
    if a.dry_run:
        say("dry run: ничего не записано")
        if a.report:
            open(a.report, "w", encoding="utf-8").write("\n".join(out) + "\n")
        return 0

    # ── запись ────────────────────────────────────────────────────────────────
    for f, src, dst, msrc, mdst in plan:
        shutil.copyfile(src, dst)
        os.makedirs(os.path.dirname(mdst), exist_ok=True)
        shutil.copyfile(msrc, mdst)
    for f, _src, _dst, _msrc, _mdst in plan:
        rel = f["rel"]
        if f["root"] == "sounds":
            if texts["MANIFEST_canon_144.txt"] is not None:
                texts["MANIFEST_canon_144.txt"] = set_row(texts["MANIFEST_canon_144.txt"], "sounds/" + rel, f["new_sha256"])
            if texts["SHA256SUMS_all.txt"] is not None:
                texts["SHA256SUMS_all.txt"] = set_row(texts["SHA256SUMS_all.txt"], rel, f["new_sha256"])
            if texts["MANIFEST_ogg.txt"] is not None:
                texts["MANIFEST_ogg.txt"] = set_size_row(texts["MANIFEST_ogg.txt"], rel, f["new_bytes"])
    for name, text in texts.items():
        if text is not None:
            with open(os.path.join(a.bank, name), "w", encoding="utf-8", newline="") as fh:
                fh.write(text)
    if bm_new:
        with open(bm_path, "w", encoding="utf-8") as fh:
            fh.write(bm_new)
    # masters/SHA256SUMS.txt
    ms_path = os.path.join(a.bank, "masters", "SHA256SUMS.txt")
    rows, order = {}, []
    for line in read(ms_path).splitlines():
        if not line.strip():
            continue
        digest, key = line.split("  ", 1)
        rows[key] = digest
        order.append(key)
    was_sorted = order == sorted(order)
    for f, _src, _dst, _msrc, mdst in plan:
        key = "./%s/%s" % (f["master"]["root"], f["master"]["rel"])
        if key not in rows:
            order.append(key)
        rows[key] = sha(mdst)
    if was_sorted:
        order = sorted(order)
    with open(ms_path, "w", encoding="utf-8", newline="") as fh:
        fh.write("".join("%s  %s\n" % (rows[k], k) for k in order))

    # ── проверка после записи ─────────────────────────────────────────────────
    bad = []
    for f, _src, dst, _msrc, mdst in plan:
        if sha(dst) != f["new_sha256"]:
            bad.append("файл не заменён: %s/%s" % (f["root"], f["rel"]))
        if sha(mdst) != f["master"]["sha256"]:
            bad.append("мастер не записан: %s/%s" % (f["master"]["root"], f["master"]["rel"]))
        if f["root"] == "sounds":
            if texts["MANIFEST_canon_144.txt"] is not None and get_row(texts["MANIFEST_canon_144.txt"], "sounds/" + f["rel"]) != f["new_sha256"]:
                bad.append("MANIFEST_canon_144.txt: строка не обновлена (%s)" % f["rel"])
            if texts["SHA256SUMS_all.txt"] is not None and get_row(texts["SHA256SUMS_all.txt"], f["rel"]) != f["new_sha256"]:
                bad.append("SHA256SUMS_all.txt: строка не обновлена (%s)" % f["rel"])
            if texts["MANIFEST_ogg.txt"] is not None and get_size_row(texts["MANIFEST_ogg.txt"], f["rel"]) != f["new_bytes"]:
                bad.append("MANIFEST_ogg.txt: строка не обновлена (%s)" % f["rel"])
    for k, rec in bm_checks:
        p = os.path.join(a.bank, k)
        if not os.path.isfile(p) or sha(p) != rec["file_sha256"] or os.path.getsize(p) != rec["file_size"]:
            bad.append("baseline_master.json: запись не соответствует файлу банка (%s)" % k)
    n_sum = 0
    for key, digest in rows.items():
        p = os.path.join(a.bank, "masters", key[2:])
        n_sum += 1
        if not os.path.isfile(p) or sha(p) != digest:
            bad.append("masters/SHA256SUMS.txt: сумма не сходится (%s)" % key)
    if bad:
        say("ПРОВАЛ ПОСЛЕ ЗАПИСИ:")
        for x in bad:
            say("  x " + x)
        if a.report:
            open(a.report, "w", encoding="utf-8").write("\n".join(out) + "\n")
        return 1
    say("OK: заменено файлов %d, мастеров %d, записей baseline_master.json %d; строк masters/SHA256SUMS.txt проверено %d"
        % (len(plan), len(plan), len(bm_checks), n_sum))
    if a.report:
        open(a.report, "w", encoding="utf-8").write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
