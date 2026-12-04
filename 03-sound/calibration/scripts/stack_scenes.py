#!/usr/bin/env python3
"""Сцены наложения (гейт «сцена»): по одному звуку каждого события сцены в окне 50 мс.

Модель движка (1.20.1): каждый источник получает усиление clamp(v_json × v_code, 0, 1),
OpenAL складывает источники в float, выход устройства клиппируется выше 0 dBFS.
«Перегруз» — истинный пик суммы выше 0 dBTP.

Гейт: в режиме «по одному файлу каждого события» (k = числу событий сцены) ни один
розыгрыш не превышает 0 dBTP. Режим «любые k файлов сцены» — справочный: он смешивает
сцену с «толпой» одного события (её проверяет Г7 при k=2, см. stack_p1.py).

«Было»: банк Пакета 0 (CARNIS_P0_PREV) с его sounds.json и множителями вызовов из
callsites.json. «Стало»: банк Пакета 1 (CARNIS_P0) с новым sounds.json и
множителями вызовов из heard_all.json (final_tables.py).

Входы: CARNIS_P0, CARNIS_P0_PREV, CARNIS_CALIB_DATA (callsites.json, heard_all.json).
Выход: CARNIS_CALIB_OUT/p1_stack_scenes.json; таблица печатается в stdout.
Код возврата: 0 — гейт пройден, 2 — есть перегруз, 1 — ошибка входов.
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
    ap.add_argument("--union-repeats", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=M.SEED,
                    help="зерно розыгрышей; для независимой проверки берите не то, что у p1_headroom.py")
    a = ap.parse_args()

    calls = {e["event"]: e for e in json.load(open(os.path.join(DATA, "callsites.json"), encoding="utf-8"))["events"]}
    heard = json.load(open(os.path.join(DATA, "heard_all.json"), encoding="utf-8"))["mod"]
    v_prev = {ev: (c.get("v_code_max") or 1.0) for ev, c in calls.items()}
    v_new = {ev: m.get("v_code", 1.0) for ev, m in heard.items()}
    events = sorted({ev for _, evs, _ in M.SCENES for ev in evs})
    missing = [ev for ev in events if ev not in heard]
    if missing:
        print("нет в heard_all.json:", missing)
        return 1

    state = {}
    for tag, root, vcode, rep in (("before", PREV, v_prev, a.before_repeats), ("after", ROOT, v_new, a.repeats)):
        state[tag] = {"root": root, "repeats": rep, "vcode": vcode,
                      "bank": M.load_bank(root, events),
                      "gains": {ev: [min(max(v * vcode.get(ev, 1.0), 0.0), 1.0) for _, v in M.sound_entries(root, ev)]
                                for ev in events}}

    out, bad = [], []
    for name, evs, ks in M.SCENES:
        rows = {}
        for tag, st in state.items():
            rep = st["repeats"]
            r = [("по одному", len(evs), M.stats(M.each(st["bank"], st["gains"], evs, rep, a.seed)))]
            for k in ks:
                r.append(("любые файлы", k, M.stats(M.union(st["bank"], st["gains"], evs, k, a.union_repeats, a.seed))))
            rows[tag] = r
        files = [f for ev in evs for f, _ in M.sound_entries(state["after"]["root"], ev)]
        print("%s — событий %d, файлов %d" % (name, len(evs), len(files)))
        print("   %-12s %2s | %-26s | %-26s" % ("режим", "k", "было: мед  p95   макс  доля>0", "стало: мед  p95   макс  доля>0"))
        for i in range(len(rows["before"])):
            mode, k, b = rows["before"][i]
            _, _, c = rows["after"][i]
            print("   %-12s %2d | %+6.2f %+6.2f %+6.2f %5.1f%% | %+6.2f %+6.2f %+6.2f %5.1f%%" % (
                mode, k, b["median_dbtp"], b["p95_dbtp"], b["max_dbtp"], 100 * b["share_over_0"],
                c["median_dbtp"], c["p95_dbtp"], c["max_dbtp"], 100 * c["share_over_0"]))
        each = rows["after"][0][2]
        if each["over_0"] == 0:
            print("   вывод: по одному файлу каждого события перегруза нет (макс %+.2f dBTP, 0 из %d)" % (
                each["max_dbtp"], each["repeats"]))
        else:
            print("   вывод: ЕСТЬ ПЕРЕГРУЗ — %d из %d розыгрышей выше 0 dBTP (макс %+.2f)" % (
                each["over_0"], each["repeats"], each["max_dbtp"]))
            bad.append(name)
        out.append({"scene": name, "events": evs, "files": files,
                    "gains": {ev: state["after"]["gains"][ev] for ev in evs},
                    "before": [{"mode": m, "k": k, **st} for m, k, st in rows["before"]],
                    "after": [{"mode": m, "k": k, **st} for m, k, st in rows["after"]]})
    json.dump(out, open(os.path.join(OUT, "p1_stack_scenes.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("сцен: %d | перегруз в режиме «по одному»: %d %s" % (len(out), len(bad), " ".join(bad)))
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
