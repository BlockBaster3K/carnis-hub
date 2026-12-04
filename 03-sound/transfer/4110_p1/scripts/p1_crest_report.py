#!/usr/bin/env python3
"""Отчёт crest/атака по файлам Пакета 1 и записи `baseline_master.json`.

Зачем. Гейт `tools/crest_master.py` сверяет изменённый файл с МАСТЕРОМ (PCM до
кодирования) и берёт допуск `max(порог_типа, baseline(M) + 0,05)`. Для 31 файла
Пакета 1 мастера лежат в `masters/sounds_2026-12-03/` (28 файлов канона) и
`masters/sounds_380/entity/` (3 файла заражённых — заменяют прежние мастера).
Скрипт считает те же величины, что и гейт, по каждому файлу и приводит
`baseline_master.json` в соответствие с банком.

`baseline_master` — шум кодека на мастере: мастер кодируется номинальным
пресетом банка (ffmpeg libvorbis -b:a 160k, моно 44100, без метаданных), и
`baseline_master = |crest(перекод) − crest(мастер)|`. `repro_delta` — насколько
этот шум совпал с реальным отклонением файла: `|delta_crest − baseline_master|`.

Три класса записей (второй и третий — файлы, которых Пакет 1 не трогал):

  без флага      файлы Пакета 1, у которых есть запись (6 файлов): числа
                 пересчитываются по новому мастеру, запись обновляется целиком;
  `--extend`     файл перекодировали до Пакета 1, запись устарела только по
                 sha256 и размеру: числа записи подтверждаются пересчётом,
                 обновляются sha256 и размер;
  `--refresh`    файл изменился до Пакета 1, числа записи устарели: запись
                 пересчитывается по мастеру банка.

Строки классов `--extend` и `--refresh` идут в отдельный отчёт (`--extra-report`),
чтобы отчёт Пакета 1 оставался отчётом ровно о 31 файле.

Запуск:
    FFMPEG=… PYTHONPATH=/tmp/pylibs python3 p1_crest_report.py \
        --tools /tmp/c4110/tools --pkg /tmp/work/p1 --files /tmp/work/files_a.json \
        --masters ../masters --baseline /tmp/c4110/03-sound/baseline_master.json \
        --out-json ../bank_overlay/baseline_master.json --report ../reports/crest_p1.txt \
        [--bank /tmp/c4110/03-sound --extend … --refresh … --extra-report ../reports/baseline_extra.txt]
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dump_like(raw, orig, new):
    """Сериализовать `new` в том же виде, в каком лежит исходный файл банка (`orig`):
    у `baseline_master.json` тега это `indent=1` без завершающего перевода строки.
    Формат не угадывается — он проверяется побайтовым round-trip исходного документа;
    если ни один вариант не совпал, файл трогать нельзя (иначе оверлей
    переформатирует всё)."""
    for ind in (1, 2, 4, None):
        for nl in ("", "\n"):
            if json.dumps(orig, ensure_ascii=False, indent=ind) + nl == raw:
                return json.dumps(new, ensure_ascii=False, indent=ind) + nl
    raise SystemExit("формат JSON банка не распознан (round-trip не совпал) — запись отменена")


def find_bank_master(bank_masters, bank, rel):
    """Порядок поиска мастера в банке — как у гейта: точный путь, датированные
    корни `sounds*` в обратном лексикографическом порядке, плоский `sounds/_z21`."""
    name = os.path.basename(rel)[:-4]
    cands = [os.path.join(bank_masters, bank, rel[:-4] + ".flac")]
    dated = sorted((n for n in os.listdir(bank_masters)
                    if os.path.isdir(os.path.join(bank_masters, n)) and n not in ("sounds", "sounds_380")
                    and n.startswith("sounds")), reverse=True) if os.path.isdir(bank_masters) else []
    for n in dated:
        cands += [os.path.join(bank_masters, n, rel[:-4] + ".flac"), os.path.join(bank_masters, n, name + ".flac")]
    cands += [os.path.join(bank_masters, "sounds", "_z21", name + ".flac"),
              os.path.join(bank_masters, "sounds_380", "_z21", name + ".flac")]
    for c in cands:
        if os.path.isfile(c):
            return c
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tools", required=True, help="каталог tools тега v4.11.0 (модуль crest_master)")
    ap.add_argument("--pkg", required=True, help="распакованный пакет с Пакетом 1")
    ap.add_argument("--files", required=True, help="отчёт сборщика p1_build_files.py (files_a.json)")
    ap.add_argument("--masters", required=True, help="каталог masters поставки")
    ap.add_argument("--baseline", required=True, help="03-sound/baseline_master.json тега")
    ap.add_argument("--out-json", required=True)
    ap.add_argument("--report", required=True)
    ap.add_argument("--recode", default="160k")
    ap.add_argument("--bank", default="/tmp/c4110/03-sound",
                    help="03-sound банка релиза: файлы и мастера для --extend / --refresh")
    ap.add_argument("--extend", nargs="*", default=[], metavar="БАНК/путь.ogg")
    ap.add_argument("--refresh", nargs="*", default=[], metavar="БАНК/путь.ogg")
    ap.add_argument("--extra-report")
    a = ap.parse_args()

    sys.path.insert(0, a.tools)
    import crest_master as cm  # noqa: E402

    types = cm._table_types(cm.CREST_TABLE)
    raw = open(a.baseline, encoding="utf-8").read()
    doc = json.loads(raw)
    recs = doc["files"]
    by_name = {r["file"]: r for r in recs}
    ffmpeg = os.environ.get("FFMPEG") or shutil.which("ffmpeg")
    if not ffmpeg:
        print("нет ffmpeg — baseline(M) не измерить")
        return 1

    def recode_baseline(master, c_m):
        """Шум кодека на мастере. Мастер читается самим ffmpeg в его настоящей
        шкале [-1, 1]: декод 24-битного FLAC через PyAV приходит в целочисленной
        шкале, а libvorbis на фиксированном битрейте шумит по-разному в
        зависимости от абсолютного уровня — масштабировать нельзя. Выход гейта не
        трогаем: crest — отношение, шкала ему безразлична."""
        with tempfile.TemporaryDirectory() as td:
            ogg = os.path.join(td, "recode.ogg")
            raw = subprocess.run([ffmpeg, "-v", "error", "-i", master, "-f", "f32le", "-ac", "1", "-ar", "44100", "-"],
                                 capture_output=True)
            if raw.returncode != 0:
                raise SystemExit("ffmpeg (декод мастера): " + raw.stderr.decode()[:300])
            p = subprocess.run([ffmpeg, "-v", "error", "-y", "-f", "f32le", "-ar", "44100", "-ac", "1", "-i", "-",
                                "-c:a", "libvorbis", "-b:a", a.recode, "-map_metadata", "-1", ogg],
                               input=raw.stdout, capture_output=True)
            if p.returncode != 0:
                raise SystemExit("ffmpeg: " + p.stderr.decode()[:300])
            return abs(cm._crest(cm._decode(ogg)[0]) - c_m)

    p1_rels = {r["file"] for r in json.load(open(a.files, encoding="utf-8"))}
    todo = [("p1", rel, None) for rel in sorted(p1_rels)]
    todo += [("extend", k.split("/", 1)[1], k.split("/", 1)[0]) for k in a.extend]
    todo += [("refresh", k.split("/", 1)[1], k.split("/", 1)[0]) for k in a.refresh]
    if (a.extend or a.refresh) and not a.extra_report:
        print("--extend / --refresh без --extra-report: строки пойдут в основной отчёт")

    rows, updates = {"p1": [], "extra": []}, {}
    for cls, rel, bank in todo:
        pkg_file = os.path.join(a.pkg, cm.SOUND_SUBDIR, rel)
        if cls == "p1":
            m_dated = os.path.join(a.masters, "sounds_2026-12-03", rel[:-4] + ".flac")
            m_380 = os.path.join(a.masters, "sounds_380", rel[:-4] + ".flac")
            master = m_dated if os.path.isfile(m_dated) else m_380
            rec = by_name.get("sounds_380/" + rel) or by_name.get("sounds/" + rel)
        else:
            master = find_bank_master(os.path.join(a.bank, "masters"), bank, rel)
            rec = by_name.get(bank + "/" + rel)
            if rec is None:
                print("%s: нет записи %s/%s" % (cls, bank, rel))
                return 1
            bank_file = os.path.join(a.bank, bank, rel)
            if not os.path.isfile(bank_file) or not os.path.isfile(pkg_file) or sha256_of(bank_file) != sha256_of(pkg_file):
                print("%s: файл банка и файла пакета расходятся: %s/%s" % (cls, bank, rel))
                return 1
        if not os.path.isfile(master) or not os.path.isfile(pkg_file):
            print("нет мастера или файла:", rel)
            return 1
        # ключи таблицы у гейта — без префикса банка (sounds/… и sounds_380/… сливаются)
        typ, thr, base_tbl = types.get(rel) or (None, None, 0.0)
        if rec:
            typ, thr = rec["signal_type"], rec["threshold"]
        if typ is None:
            print("нет типа сигнала (ни таблицы, ни записи):", rel)
            return 1
        got, ref = cm._decode(pkg_file), cm._decode(master)
        c_m, c_f = cm._crest(ref[0]), cm._crest(got[0])
        d = abs(c_f - c_m)
        am, af = cm._attack(ref[0], ref[1]), cm._attack(got[0], got[1])
        base, src = base_tbl, "таблица"
        if rec:
            base, src = recode_baseline(master, c_m), "baseline(M), перекод %s" % a.recode
        tol = max(thr, base + 0.05)
        dur = len(got[0]) / got[1]
        full = {"kbps_actual": round(os.path.getsize(pkg_file) * 8 / dur / 1000, 1),
                "crest_master": round(c_m, 3), "crest_file": round(c_f, 3), "delta_crest": round(d, 3),
                "baseline_master": round(base, 3), "repro_delta": round(abs(d - base), 3),
                "file_sha256": sha256_of(pkg_file), "file_size": os.path.getsize(pkg_file),
                "tolerance": round(tol, 3)}
        if rec and cls in ("p1", "refresh"):
            updates[rec["file"]] = dict(rec, **full)
        elif rec and cls == "extend":
            # файл не менялся: запись устарела только по sha256/размеру. Числа записи
            # обязаны подтвердиться пересчётом — иначе это не «освежение», а подмена.
            bad = [k for k in ("crest_master", "crest_file", "delta_crest", "baseline_master")
                   if abs(full[k] - rec[k]) > 5e-4]
            if bad:
                print("--extend: %s — числа записи не совпали с пересчётом: %s" % (rel, ", ".join(
                    "%s %.3f ≠ %.3f" % (k, rec[k], full[k]) for k in bad)))
                return 1
            updates[rec["file"]] = dict(rec, file_sha256=full["file_sha256"], file_size=full["file_size"])
        rows["p1" if cls == "p1" else "extra"].append(
            (cls, rel, typ, thr, c_m, c_f, d, tol, src, (am, af), os.path.basename(master)))

    def render(title, head, items):
        lines = [title, head,
                 "# допуск = max(порог типа, baseline + 0,05); атака — отчётная метрика (R22), нормой не является",
                 "%-44s %-5s %7s %7s %7s %7s %-26s %s" % ("файл", "тип", "crest M", "crest F", "Δcrest", "допуск", "baseline", "Δатаки"),
                 ""]
        worst = (0.0, "")
        for cls, rel, typ, thr, c_m, c_f, d, tol, src, (am, af), mname in items:
            da = "—" if am is None or af is None else ("%.3f" % abs(af - am) if am >= -20.0 else "окно 0-10 мс < -20 дБ")
            flag = "" if d <= tol else "  ✗ СВЕРХ ДОПУСКА"
            if d > worst[0]:
                worst = (d, rel)
            lines.append("%-44s %-5s %7.3f %7.3f %7.3f %7.3f %-26s %s%s" % (rel, typ, c_m, c_f, d, tol, src, da, flag))
        over = [r for r in items if r[6] > r[7]]
        lines += ["", "файлов: %d | сверх допуска: %d | худший Δcrest %.3f дБ (%s)" % (len(items), len(over), worst[0], worst[1])]
        return lines, over

    lines, over = render(
        "# crest и атака файлов Пакета 1 против их мастеров (те же функции, что у гейта crest_master.py)",
        "# мастера: masters/sounds_2026-12-03/ (канон) и masters/sounds_380/entity/ (заражённые, заменяют прежние)",
        rows["p1"])
    p1_keys = sorted(k for k in updates if k.split("/", 1)[1] in p1_rels)
    lines += ["", "записи baseline_master.json файлов Пакета 1 (обновлены по новым мастерам): %d" % len(p1_keys)]
    for name in p1_keys:
        old, new = by_name[name], updates[name]
        lines.append("   %s: Δcrest %.3f → %.3f, baseline(M) %.3f → %.3f, допуск %.3f → %.3f, repro_delta %.3f"
                     % (name, old["delta_crest"], new["delta_crest"], old["baseline_master"], new["baseline_master"],
                        old["tolerance"], new["tolerance"], new["repro_delta"]))
    text = "\n".join(lines) + "\n"
    with open(a.report, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)

    over_extra = []
    if rows["extra"]:
        xlines, over_extra = render(
            "# Записи baseline_master.json файлов, которых Пакет 1 не трогал",
            "# extend — файл перекодирован до Пакета 1: числа записи подтверждены пересчётом, обновлены sha256 и размер;\n"
            "# refresh — файл изменён до Пакета 1: запись пересчитана по мастеру банка",
            rows["extra"])
        xlines += ["", "класс  %s" % ", ".join(
            "%s %d" % (c, sum(1 for r in rows["extra"] if r[0] == c)) for c in ("extend", "refresh") if any(r[0] == c for r in rows["extra"]))]
        for name in sorted(k for k in updates if k not in p1_keys):
            old, new = by_name[name], updates[name]
            if new["delta_crest"] != old["delta_crest"] or new["baseline_master"] != old["baseline_master"]:
                xlines.append("   refresh %s: Δcrest %.3f → %.3f, baseline(M) %.3f → %.3f, допуск %.3f → %.3f"
                              % (name, old["delta_crest"], new["delta_crest"], old["baseline_master"],
                                 new["baseline_master"], old["tolerance"], new["tolerance"]))
            else:
                xlines.append("   extend  %s: sha256 %s… → %s…, размер %d → %d"
                              % (name, old["file_sha256"][:12], new["file_sha256"][:12], old["file_size"], new["file_size"]))
        xtext = "\n".join(xlines) + "\n"
        with open(a.extra_report or a.report, "a", encoding="utf-8") as fh:
            fh.write(("\n" if not a.extra_report else "") + xtext)
        print(xtext)

    # ── baseline_master.json: те же записи, обновлённые — на месте
    out = dict(doc)
    out["files"] = [updates.get(r["file"], r) for r in recs]
    n_ext = sum(1 for k in updates if k not in p1_keys and updates[k]["delta_crest"] == by_name[k]["delta_crest"])
    n_ref = len(updates) - len(p1_keys) - n_ext
    parts = ["%d файлов Пакета 1 (новые мастера, пересчитаны crest и baseline(M))" % len(p1_keys)]
    if n_ext:
        parts.append("у %d файлов обновлены sha256 и размер (файлы перекодированы до Пакета 1, числа записей "
                     "подтверждены пересчётом)" % n_ext)
    if n_ref:
        parts.append("%d записей пересчитаны по мастеру банка (файлы изменены до Пакета 1)" % n_ref)
    out["p1_update"] = ("2026-12-03, Пакет 1: обновлены %d записей — %s; остальные %d записей не тронуты"
                        % (len(updates), ", ".join(parts), len(recs) - len(updates)))
    text_out = dump_like(raw, doc, out)          # сначала формат, потом запись
    with open(a.out_json, "w", encoding="utf-8") as fh:
        fh.write(text_out)
    return 2 if over or over_extra else 0


if __name__ == "__main__":
    sys.exit(main())
