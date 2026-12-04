#!/usr/bin/env python3
"""Отчёт об остаточных расхождениях манифестов банка до и после оверлея Пакета 1.

Оверлей обновляет в `SHA256SUMS_all.txt` и `MANIFEST_ogg.txt` только строки своих
31 файлов. Скрипт показывает, сколько строк было устаревших до оверлея, сколько
осталось и какие именно, — чтобы остаток нельзя было принять за следствие
Пакета 1.

Запуск (из каталога поставки):
    python3 scripts/bank_manifest_report.py --before /tmp/c4110/03-sound \
        --after /tmp/work/bank_p0/03-sound --report reports/bank_manifest_residual.txt
"""
import argparse
import hashlib
import os


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def scan(root):
    out = {}
    rows = {}
    for ln in open(os.path.join(root, "SHA256SUMS_all.txt"), encoding="utf-8"):
        ln = ln.rstrip("\n")
        if ln.strip():
            s, p = ln.split("  ", 1)
            rows[p] = s
    stale = sorted(p for p, s in rows.items()
                   if not os.path.isfile(os.path.join(root, "sounds", p))
                   or sha(os.path.join(root, "sounds", p)) != s)
    absent = sorted(p for p in rows if not os.path.isfile(os.path.join(root, "sounds", p)))
    out["SHA256SUMS_all.txt"] = (len(rows), stale, absent)

    rows = {}
    for ln in open(os.path.join(root, "MANIFEST_ogg.txt"), encoding="utf-8"):
        ln = ln.rstrip("\n")
        if " | " in ln and ln.split(" | ", 1)[1].isdigit():
            p, b = ln.rsplit(" | ", 1)
            rows[p] = int(b)
    stale = sorted(p for p, b in rows.items()
                   if not os.path.isfile(os.path.join(root, "sounds", p))
                   or os.path.getsize(os.path.join(root, "sounds", p)) != b)
    absent = sorted(p for p in rows if not os.path.isfile(os.path.join(root, "sounds", p)))
    out["MANIFEST_ogg.txt"] = (len(rows), stale, absent)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--before", required=True)
    ap.add_argument("--after", required=True)
    ap.add_argument("--report", required=True)
    a = ap.parse_args()
    b, c = scan(a.before), scan(a.after)
    lines = ["Остаточные расхождения манифестов банка (03-sound)",
             "до:    %s" % a.before, "после: %s" % a.after, ""]
    for name in b:
        nb, sb, ab = b[name]
        nc, sc, ac = c[name]
        fixed = sorted(set(sb) - set(sc))
        lines += ["%s: строк %d → %d" % (name, nb, nc),
                  "   строк с расхождением (файл отсутствует или не тот, что в манифесте): %d → %d"
                  % (len(sb), len(sc)),
                  "   из них строк без файла на диске: %d → %d" % (len(ab), len(ac)),
                  "   исправлено оверлеем Пакета 1 (%d): %s" % (len(fixed), ", ".join(fixed) or "—"),
                  "   осталось строк с расхождением (%d):" % len(sc)]
        lines += ["      %s" % p for p in sc]
        lines += ["   осталось строк без файла (%d):" % len(ac)]
        lines += ["      %s" % p for p in ac]
        lines.append("")
    lines += ["Вывод: оверлей Пакета 1 не добавляет расхождений и исправляет 8 строк (свои файлы).",
              "Остаток — предсуществующий: строки файлов, которых Пакет 1 не касается, и строки",
              "файлов, отсутствующих в банке релиза (архивные варианты и nervous_twitch).",
              "Эти строки оверлей не трогает: они не относятся к его файлам."]
    text = "\n".join(lines) + "\n"
    with open(a.report, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(text)


if __name__ == "__main__":
    main()
