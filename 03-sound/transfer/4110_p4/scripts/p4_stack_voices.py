#!/usr/bin/env python3
"""«Толпа» однофайловых голосов на банке Пакета 3 и на банке Пакета 4.

Пакет 2 оставил известное ограничение: у 29 голосов по одному файлу, две одинаковые
копии складываются в один пик (13 из 29 при k=2 выше 0 dBTP). Пакет 3 пересобрал
все файлы, Пакет 4 пересобрал их ещё раз (голоса получили высоту и слоги), поэтому
числа пересчитываются тем же движком
(`03-sound/calibration/scripts/scene_model.py`), тем же окном задержек 0…50 мс и
теми же громкостями `sounds.json`. Множитель кода у маршрута `HiveVoices` — 1,0
(в `heard_all.json` калибровки Пакета 2 для этих событий записан 1,0).

Это отчёт, а не гейт: перегруз однофайловых голосов снимается вариантами и
вариацией высоты, а не громкостью в `sounds.json` (Пакеты 3 и 4 их не добавляли).

Запуск (из каталога поставки):
    PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/p4_stack_voices.py \
        --p3 /tmp/work/p3/src/main/resources/assets/carnis \
        --p4 /tmp/work/p4/src/main/resources/assets/carnis \
        --src /tmp/work/p3/src/main/java --repeats 2000 --out reports/p4_stack_voices.txt
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.normpath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(HUB, "03-sound", "calibration", "scripts"))
import scene_model as M  # noqa: E402


def voices(src):
    """{существо: {роль: событие}} из HiveVoices.java + ModSounds.java."""
    ms = open(os.path.join(src, "com", "carnis", "mod", "init", "ModSounds.java"), encoding="utf-8").read()
    const2ev = dict(re.findall(
        r"RegistryObject<SoundEvent>\s+([A-Z0-9_]+)\s*=\s*\n?\s*registerVariableRangeSound\(\"([^\"]+)\"\)", ms))
    hv = open(os.path.join(src, "com", "carnis", "mod", "entity", "HiveVoices.java"), encoding="utf-8").read()
    out = {}
    for m in re.finditer(r"^\s*([A-Z][A-Z0-9_]*)\s*\(([^)]*)\)\s*,", hv, re.M):
        row = {}
        for role, arg in zip(("ambient", "attack", "hurt", "death"), [x.strip() for x in m.group(2).split(",")]):
            mm = re.fullmatch(r"ModSounds\.([A-Z0-9_]+)", arg)
            if mm:
                row[role] = const2ev[mm.group(1)]
        out[m.group(1)] = row
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--p3", required=True)
    ap.add_argument("--p4", required=True)
    ap.add_argument("--src", required=True)
    ap.add_argument("--repeats", type=int, default=2000)
    ap.add_argument("--ks", type=int, nargs="+", default=[2, 3])
    ap.add_argument("--seed", type=int, default=20261204)
    ap.add_argument("--out")
    a = ap.parse_args()

    table = voices(a.src)
    events = sorted({ev for row in table.values() for ev in row.values()})
    if not events:
        print("в коде нет HiveVoices.java — нечего считать")
        return 1
    res = {}
    for name, root in (("P3", a.p3), ("P4", a.p4)):
        bank = M.load_bank(root, events)
        gains = {ev: [min(max(v, 0.0), 1.0) for _, v in M.sound_entries(root, ev)] for ev in events}
        res[name] = {ev: {k: M.stats(M.crowd(bank, gains, ev, k, a.repeats, a.seed)) for k in a.ks} for ev in events}
        print("банк %s загружен: %d событий" % (name, len(events)), flush=True)

    lines = ["«Толпа» одного голоса: k одновременных копий, задержки 0…%d мс, %d розыгрышей, seed %d"
             % (M.SPREAD_MS, a.repeats, a.seed),
             "громкость — sounds.json (множитель кода HiveVoices = 1,0); пик суммы в dBTP", ""]
    for k in a.ks:
        lines.append("k = %d" % k)
        lines.append("%-38s | %7s %7s %7s %6s | %7s %7s %7s %6s" % (
            "событие", "P3 мед", "P3 p95", "P3 макс", "P3 >0", "P4 мед", "P4 p95", "P4 макс", "P4 >0"))
        b3 = b4 = 0
        for ev in events:
            s2, s3 = res["P3"][ev][k], res["P4"][ev][k]
            b3 += s2["over_0"] > 0
            b4 += s3["over_0"] > 0
            lines.append("%-38s | %+7.2f %+7.2f %+7.2f %6d | %+7.2f %+7.2f %+7.2f %6d" % (
                ev, s2["median_dbtp"], s2["p95_dbtp"], s2["max_dbtp"], s2["over_0"],
                s3["median_dbtp"], s3["p95_dbtp"], s3["max_dbtp"], s3["over_0"]))
        lines.append("голосов с перегрузом (хотя бы один розыгрыш выше 0 dBTP): Пакет 3 — %d из %d, Пакет 4 — %d из %d"
                     % (b3, len(events), b4, len(events)))
        lines.append("")
    text = "\n".join(lines) + "\n"
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
