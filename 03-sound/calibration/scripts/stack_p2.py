#!/usr/bin/env python3
"""Наложение подключённых голосов Пакета 2: «толпа» одного голоса и сцены с ним.

Зачем. Гейт Г7 (`stack_p1.py`) и гейт «сцена» (`stack_scenes.py`) работают по
многofайловым банкам и по четырём сценам Улья. Голоса Пакета 2 — однофайловые
события, и в Г7 не попадают; сцены «бой» и «смерть» для существ с новым голосом
собираются уже из других событий. Этот скрипт считает оба режима для каждого
подключённого голоса и для сцен с ним — тем же движком (`scene_model.py`), теми же
усилениями `clamp(v_json × v_code, 0, 1)` и тем же окном задержек 0…50 мс.

Что считается:
  A. «Толпа»: k одновременных копий голоса (k = 2, 3, 4) — пик суммы в dBTP.
  B. Сцены существа: «бой» = combat.flesh_hit + голос хурта (+ голос атаки, если
     он есть); «смерть» = голос смерти + combat.dismember + combat.flesh_hit_deep.
     Режим «по одному файлу каждого события» — основной; «любые 3 файла сцены» —
     справочный.

Перечень существ и их голосов берётся из `HiveVoices.java` и `ModSounds.java`
пакета (`CARNIS_MOD_SRC`), а не из списка в скрипте: сцены следуют за кодом.

Код возврата: 0 — перегруза нет ни в «толпе» k=2, ни в сценах; 2 — есть перегруз;
1 — ошибка входов. Это отчёт Пакета 2, а не замена Г7: Г7 остаётся гейтом по
многofайловым банкам.

Ожидаемый результат на Пакете 2 (проверено 2026-12-04, 20000 розыгрышей): перегруз
есть — 13 из 29 голосов в «толпе» k=2 и 15 из 20 сцен. Это не дефект калибровки, а
свойство однофайловых голосов: у события один файл, две одинаковые копии складываются
в один пик. У 23 из 28 однофайловых голосов заражённых, подключённых ещё Пакетом 1,
то же самое; ванильные голоса хурта в том же измерении дают пик до +1,0 dBTP. Снижать
громкость дальше нельзя: события уже сидят в допуске Г5 ±3 дБ от цели, а запас под
«толпу» съел бы слышимость. Поэтому для Пакета 2 отчёт снимается с `--informational`
(код 0), а ограничение записано в README поставки и в плане. Снижать его должен Пакет 3
(варианты, вариация высоты, переуровень файлов), а не громкость в `sounds.json`; полностью
перегруз не снимается — гарантированный запас в 6 дБ по пику файла потребовал бы
переуровня файлов.

Входы: CARNIS_P0 (банк Пакета 2), CARNIS_MOD_SRC (код Пакета 2), CARNIS_CALIB_DATA
(heard_all.json — множители вызовов).
Выход: CARNIS_CALIB_OUT/p2_stack.json; таблица печатается в stdout.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene_model as M  # noqa: E402

ROOT = os.environ.get("CARNIS_P0", "/tmp/work/p2/src/main/resources/assets/carnis")
SRC = os.environ.get("CARNIS_MOD_SRC", "/tmp/work/p2/src/main/java")
DATA = os.environ.get("CARNIS_CALIB_DATA", "/tmp/work/calib_p2")
OUT = os.environ.get("CARNIS_CALIB_OUT", DATA)

FIGHT = ["combat.flesh_hit"]
DEATH = ["combat.dismember", "combat.flesh_hit_deep"]


def voices():
    """{существо: {роль: событие}} из HiveVoices.java + ModSounds.java."""
    ms = open(os.path.join(SRC, "com", "carnis", "mod", "init", "ModSounds.java"), encoding="utf-8").read()
    const2ev = dict(re.findall(
        r"RegistryObject<SoundEvent>\s+([A-Z0-9_]+)\s*=\s*\n?\s*registerVariableRangeSound\(\"([^\"]+)\"\)", ms))
    hv = open(os.path.join(SRC, "com", "carnis", "mod", "entity", "HiveVoices.java"), encoding="utf-8").read()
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
    ap.add_argument("--repeats", type=int, default=20000)
    ap.add_argument("--ks", type=int, nargs="+", default=[2, 3, 4])
    ap.add_argument("--seed", type=int, default=20261204)
    ap.add_argument("--union-k", type=int, default=3)
    ap.add_argument("--union-repeats", type=int, default=2000)
    ap.add_argument("--no-scenes", action="store_true")
    ap.add_argument("--informational", action="store_true",
                    help="отчёт без кода возврата 2: перегруз однофайловых голосов — известное ограничение, "
                         "снижает Пакет 3 (варианты, вариация высоты, переуровень файлов), а не громкость в sounds.json")
    a = ap.parse_args()

    table = voices()
    if not table:
        print("в коде нет HiveVoices.java — нечего считать")
        return 1
    heard = json.load(open(os.path.join(DATA, "heard_all.json"), encoding="utf-8"))["mod"]
    v_code = {ev: m.get("v_code", 1.0) for ev, m in heard.items()}
    events = sorted({ev for row in table.values() for ev in row.values()})
    scenes = []
    if not a.no_scenes:
        for who, row in table.items():
            if "hurt" in row:
                scenes.append(("бой: %s" % who, FIGHT + [row["hurt"]] + ([row["attack"]] if "attack" in row else [])))
            if "death" in row:
                scenes.append(("смерть: %s" % who, [row["death"]] + DEATH))
    partners = sorted({ev for _n, evs in scenes for ev in evs} - set(events))
    need = events + partners
    missing = [ev for ev in need if ev not in heard]
    if missing:
        print("нет в heard_all.json:", missing)
        return 1
    print("загрузка банка: %d событий, %d файлов" % (len(need), sum(len(M.sound_entries(ROOT, ev)) for ev in need)), flush=True)
    bank = M.load_bank(ROOT, need)
    gains = {ev: [min(max(v * v_code.get(ev, 1.0), 0.0), 1.0) for _, v in M.sound_entries(ROOT, ev)] for ev in need}

    out = {"seed": a.seed, "repeats": a.repeats, "root": ROOT, "voices": table, "crowd": [], "scenes": []}
    bad_crowd, bad_scene = [], []
    print("\nA. «Толпа» одного голоса, %d розыгрышей, задержки 0…%d мс" % (a.repeats, M.SPREAD_MS))
    print("%-40s %2s | %7s %7s %7s | %9s %9s" % ("событие", "k", "медиана", "p95", "макс", "доля >0", ">0 из N"))
    for ev in events:
        rows = []
        for k in a.ks:
            st = M.stats(M.crowd(bank, gains, ev, k, a.repeats, a.seed))
            rows.append({"k": k, **st})
            print("%-40s %2d | %+7.2f %+7.2f %+7.2f | %8.2f%% %9d" % (
                ev if k == a.ks[0] else "", k, st["median_dbtp"], st["p95_dbtp"], st["max_dbtp"],
                100 * st["share_over_0"], st["over_0"]), flush=True)
        out["crowd"].append({"event": ev, "gains": gains[ev], "rows": rows})
        if rows[0]["over_0"] > 0:
            bad_crowd.append(ev)

    if scenes:
        print("\nB. Сцены с подключённым голосом")
        for name, evs in scenes:
            each = M.stats(M.each(bank, gains, evs, a.repeats, a.seed))
            uni = M.stats(M.union(bank, gains, evs, a.union_k, a.union_repeats, a.seed))
            out["scenes"].append({"scene": name, "events": evs, "each": each, "union": {"k": a.union_k, **uni}})
            print("%-34s по одному: %+6.2f %+6.2f %+6.2f  доля >0 %6.2f%% (%d из %d) | любые %d: макс %+6.2f, доля >0 %6.2f%%" % (
                name, each["median_dbtp"], each["p95_dbtp"], each["max_dbtp"], 100 * each["share_over_0"],
                each["over_0"], each["repeats"], a.union_k, uni["max_dbtp"], 100 * uni["share_over_0"]), flush=True)
            if each["over_0"] > 0:
                bad_scene.append(name)

    json.dump(out, open(os.path.join(OUT, "p2_stack.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nголосов: %d (событий %d) | перегруз «толпы» при k=%d: %d %s | сцен с перегрузом: %d %s" % (
        len(table), len(events), a.ks[0], len(bad_crowd), " ".join(bad_crowd), len(bad_scene), "; ".join(bad_scene)))
    if a.informational:
        print("ОТЧЁТ (не гейт): код возврата 0; перегруз, если он есть, — известное ограничение "
              "однофайловых голосов (см. README поставки).")
        return 0
    return 2 if (bad_crowd or bad_scene) else 0


if __name__ == "__main__":
    sys.exit(main())
