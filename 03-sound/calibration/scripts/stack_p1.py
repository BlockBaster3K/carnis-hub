#!/usr/bin/env python3
"""«Толпа» на банке Пакета 1 (гейт Г7): пик суммы k одновременных копий одного события.

«Было»: банк Пакета 0 (CARNIS_P0_PREV) с его sounds.json и множителями вызовов из
callsites.json. «Стало»: банк Пакета 1 (CARNIS_P0) с новым sounds.json и
множителями вызовов из heard_all.json (final_tables.py).

Гейт Г7: доля розыгрышей выше 0 dBTP при k=2 равна нулю. k=3 и k=4 — отчёт.

Входы: CARNIS_P0, CARNIS_P0_PREV, CARNIS_CALIB_DATA (callsites.json, heard_all.json, p0_meter.json).
Выход: CARNIS_CALIB_OUT/p1_stack.json; таблица печатается в stdout.
Код возврата: 0 — гейт пройден, 2 — есть банки с перегрузом при k=2, 1 — ошибка входов.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene_model as M  # noqa: E402

ROOT = os.environ.get("CARNIS_P0", "/tmp/work/p1/src/main/resources/assets/carnis")
PREV = os.environ.get("CARNIS_P0_PREV", "/tmp/work/p0/src/main/resources/assets/carnis")
DATA = os.environ.get("CARNIS_CALIB_DATA", "/tmp/work/calib_p1")
OUT = os.environ.get("CARNIS_CALIB_OUT", DATA)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=2000)
    ap.add_argument("--before-repeats", type=int, default=200)
    ap.add_argument("--ks", type=int, nargs="+", default=[2, 3, 4])
    ap.add_argument("--events", nargs="*")
    ap.add_argument("--seed", type=int, default=M.SEED,
                    help="зерно розыгрышей; для независимой проверки берите не то, что у p1_headroom.py")
    a = ap.parse_args()

    calls = {e["event"]: e for e in json.load(open(os.path.join(DATA, "callsites.json"), encoding="utf-8"))["events"]}
    heard = json.load(open(os.path.join(DATA, "heard_all.json"), encoding="utf-8"))["mod"]
    meter = {m["path"].split("assets/carnis/sounds/")[-1]: m
             for m in json.load(open(os.path.join(DATA, "p0_meter.json"), encoding="utf-8"))}
    v_prev = {ev: (c.get("v_code_max") or 1.0) for ev, c in calls.items()}
    v_new = {ev: m.get("v_code", 1.0) for ev, m in heard.items()}
    sj = json.load(open(os.path.join(ROOT, "sounds.json"), encoding="utf-8"))
    events = sorted(ev for ev in sj if len(sj[ev]["sounds"]) >= 2)
    if a.events:
        events = [ev for ev in events if ev in a.events]

    out, bad = [], []
    print("%-32s %2s | %-21s | %-21s | %s" % ("событие", "k", "было: мед p95 макс", "стало: мед p95 макс", "доля >0: было → стало"))
    for ev in events:
        ent_b = M.sound_entries(PREV, ev)
        ent_n = M.sound_entries(ROOT, ev)
        if any(meter.get(f, {}).get("duration_s", 0) > M.MAX_LEN_S for f, _ in ent_b + ent_n):
            print("%-32s пропуск: файл длиннее 30 с" % ev)
            continue
        rows = {}
        for tag, root, ent, vcode, rep in (("before", PREV, ent_b, v_prev, a.before_repeats),
                                           ("after", ROOT, ent_n, v_new, a.repeats)):
            bank = M.load_bank(root, [ev])
            gains = {ev: [min(max(v * vcode.get(ev, 1.0), 0.0), 1.0) for _, v in ent]}
            rows[tag] = {k: M.stats(M.crowd(bank, gains, ev, k, rep, a.seed)) for k in a.ks}
            rows[tag]["gains"] = gains[ev]
        for k in a.ks:
            b, c = rows["before"][k], rows["after"][k]
            print("%-32s %2d | %+6.2f %+6.2f %+6.2f | %+6.2f %+6.2f %+6.2f | %5.1f%% → %5.1f%%" % (
                ev if k == a.ks[0] else "", k, b["median_dbtp"], b["p95_dbtp"], b["max_dbtp"],
                c["median_dbtp"], c["p95_dbtp"], c["max_dbtp"], 100 * b["share_over_0"], 100 * c["share_over_0"]), flush=True)
        out.append({"event": ev, "files": [f for f, _ in ent_n], "v_json": [v for _, v in ent_n],
                    "v_code": v_new.get(ev, 1.0), "gains": rows["after"]["gains"],
                    "before": {"v_json": [v for _, v in ent_b], "v_code": v_prev.get(ev, 1.0),
                               "gains": rows["before"]["gains"], "rows": [rows["before"][k] for k in a.ks]},
                    "after": {"rows": [rows["after"][k] for k in a.ks]}})
        if rows["after"][2]["over_0"] > 0:
            bad.append(ev)
    json.dump(out, open(os.path.join(OUT, "p1_stack.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("банков: %d | перегруз при k=2: %d %s" % (len(out), len(bad), " ".join(bad)))
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
