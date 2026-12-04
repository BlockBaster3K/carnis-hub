#!/usr/bin/env python3
"""Запас под «толпу» и сцены: трим громкостей в пределах окна Г5 (Пакета 1).

Зачем. Калибровка ставит каждое событие ровно на цель (контракты волн W7…W17).
Но три ударных события на целевых уровнях в сумме дают больше 0 dBFS: движок
складывает источники в float и клиппирует выход, лимитера нет. Гейт Г7 («толпа»,
k=2) и гейт «сцена» (по одному звуку каждого события сцены) требуют нулевой доли
розыгрышей выше 0 dBTP. Этот шаг уменьшает volume событий ровно настолько, чтобы
оба гейта прошли с запасом, и не дальше окна Г5 (±cap дБ от цели).

Алгоритм (трим равномерный по файлам события, сетка с шагом `step`):
  A. Каждый многofайловый банк: минимальный трим t_A, при котором его «толпа» k=2
     не превышает −margin dBTP.
  B. Каждая сцена: минимальный общий уровень δ_S, при котором «по одному от каждого»
     не превышает −margin, если все события сцены имеют трим max(t_A, δ_S).
  Итог: trim(ev) = max(t_A(ev), max δ_S по сценам с этим событием), не больше cap.
События одной сцены отдают поровну; событие не отдаёт меньше, чем нужно для его
собственной «толпы». Затем — проверка на большем числе розыгрышей (`--verify-repeats`).

Входы: CARNIS_P0 (банк Пакета 1), CARNIS_CALIB_DATA/heard_all.json (целевые v_new
и v_code из final_tables.py).
Выход: CARNIS_CALIB_OUT/headroom.json — его читает final_tables.py (CARNIS_HEADROOM).
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene_model as M  # noqa: E402

ROOT = os.environ.get("CARNIS_P0", "/tmp/work/p1/src/main/resources/assets/carnis")
DATA = os.environ.get("CARNIS_CALIB_DATA", "/tmp/work/calib_p1")
OUT = os.environ.get("CARNIS_CALIB_OUT", DATA)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeats", type=int, default=5000)
    ap.add_argument("--verify-repeats", type=int, default=20000)
    ap.add_argument("--margin", type=float, default=0.3)
    ap.add_argument("--cap", type=float, default=3.0)
    ap.add_argument("--step", type=float, default=0.25)
    ap.add_argument("--out", default=os.path.join(OUT, "headroom.json"))
    a = ap.parse_args()

    heard = json.load(open(os.path.join(DATA, "heard_all.json"), encoding="utf-8"))["mod"]
    grid = [round(i * a.step, 2) for i in range(int(round(a.cap / a.step)) + 1)]
    top = len(grid) - 1

    # События-кандидаты: все многofайловые банки (файлы ≤ 30 с) и все события сцен.
    banks = sorted(ev for ev, m in heard.items()
                   if len(m["files"]) >= 2 and all(x["dur"] <= M.MAX_LEN_S for x in m["files"]))
    scene_events = sorted({ev for _, evs, _ in M.SCENES for ev in evs})
    events = sorted(set(banks) | set(scene_events))
    missing = [ev for ev in events if ev not in heard]
    if missing:
        print("нет в heard_all.json:", missing)
        return 1

    # v_target — цель калибровки (final_tables.py кладёт её рядом с v_new, если запас уже применён)
    v_target = {ev: [x.get("v_target", x["v_new"]) for x in heard[ev]["files"]] for ev in events}
    v_need = {ev: [x["v_need"] for x in heard[ev]["files"]] for ev in events}
    v_code = {ev: heard[ev]["v_code"] for ev in events}
    names = {ev: [x["file"] for x in heard[ev]["files"]] for ev in events}
    print("загрузка банка: %d событий, %d файлов" % (len(events), sum(len(v) for v in v_target.values())), flush=True)
    bank = M.load_bank(ROOT, events)

    def final_v(ev, i, trim):
        """Итоговый volume файла i события ev при триме trim (дБ); не выходит за окно Г5."""
        want = v_target[ev][i] * 10.0 ** (-trim / 20.0)
        r = round(want, 2)
        if abs(20.0 * math.log10(max(r, 1e-9) / v_need[ev][i])) <= a.cap + 1e-9:
            return r
        for nd in (3, 4):
            r = round(want, nd)
            if abs(20.0 * math.log10(max(r, 1e-9) / v_need[ev][i])) <= a.cap + 1e-9:
                return r
        return r

    def gains(idx):
        """Усиления всех событий при тримах idx (события без трима — 0)."""
        return {ev: [min(max(final_v(ev, i, grid[idx.get(ev, 0)]) * v_code[ev], 0.0), 1.0)
                     for i in range(len(v_target[ev]))] for ev in events}

    def crowd_ok(ev, idx, repeats):
        if ev not in banks:
            return True, None
        g = gains(idx)
        st = M.stats(M.crowd(bank, g, ev, 2, repeats), a.margin)
        return st["max_dbtp"] <= -a.margin, st

    def scene_ok(scene, idx, repeats):
        _, evs, _ = scene
        g = gains(idx)
        st = M.stats(M.each(bank, g, evs, repeats), a.margin)
        return st["max_dbtp"] <= -a.margin, st

    def first_ok(lo, hi, ok):
        """Минимальный индекс в [lo, hi], где ok(idx) истинно (ok монотонно по idx)."""
        if ok(lo):
            return lo
        if not ok(hi):
            return hi
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if ok(mid):
                hi = mid
            else:
                lo = mid
        return hi

    print("A. «толпа» k=2, %d розыгрышей, запас %.1f дБ" % (a.repeats, a.margin), flush=True)
    t_a = {ev: 0 for ev in events}
    for ev in banks:
        i = first_ok(0, top, lambda j: crowd_ok(ev, dict(t_a, **{ev: j}), a.repeats)[0])
        if i > 0:
            ok0, st0 = crowd_ok(ev, dict(t_a, **{ev: 0}), a.repeats)
            _, st1 = crowd_ok(ev, dict(t_a, **{ev: i}), a.repeats)
            print("   %-32s трим −%.2f дБ: макс %+.2f → %+.2f dBTP" % (ev, grid[i], st0["max_dbtp"], st1["max_dbtp"]), flush=True)
        t_a[ev] = i

    print("B. сцены, по одному файлу каждого события", flush=True)
    delta = {}
    for scene in M.SCENES:
        evs = scene[1]

        def ok(j, evs=evs, scene=scene):
            return scene_ok(scene, {ev: max(t_a[ev], j) for ev in evs}, a.repeats)[0]

        j = first_ok(0, top, ok)
        delta[scene[0]] = j
        st0 = scene_ok(scene, {ev: t_a[ev] for ev in evs}, a.repeats)[1]
        st1 = scene_ok(scene, {ev: max(t_a[ev], j) for ev in evs}, a.repeats)[1]
        print("   %-48s общий уровень −%.2f дБ: макс %+.2f → %+.2f dBTP" % (scene[0], grid[j], st0["max_dbtp"], st1["max_dbtp"]), flush=True)

    idx = {ev: max([t_a[ev]] + [delta[name] for name, evs, _ in M.SCENES if ev in evs]) for ev in events}
    why = {ev: set() for ev in events}
    for ev in events:
        if t_a[ev] > 0 and idx[ev] == t_a[ev]:
            why[ev].add("толпа k=2")
        for name, evs, _ in M.SCENES:
            if ev in evs and delta[name] > 0 and idx[ev] == delta[name]:
                why[ev].add("сцена «%s»" % name.split(":")[0])
        if idx[ev] > 0 and not why[ev]:
            why[ev].add("толпа k=2")

    # Итог: тримы, итоговые volume, связывающие ограничения, проверка на большем N.
    out = {"cap_db": a.cap, "margin_db": a.margin, "repeats": a.repeats, "seed": M.SEED, "spread_ms": M.SPREAD_MS,
           "events": {}, "scenes": {}}
    g = gains(idx)
    print("\nИтог (трим равномерный по файлам события):")
    print("%-32s %6s | %-22s | %-22s | %s" % ("событие", "трим", "толпа k=2: макс было→стало", "v: цель → итог", "что держит"))
    for ev in events:
        if idx[ev] == 0:
            continue
        c0 = crowd_ok(ev, dict(idx, **{ev: 0}), a.repeats)[1]
        c1 = crowd_ok(ev, idx, a.repeats)[1]
        vf = [final_v(ev, i, grid[idx[ev]]) for i in range(len(v_target[ev]))]
        out["events"][ev] = {"trim_db": grid[idx[ev]], "v_final": dict(zip(names[ev], vf)), "why": sorted(why[ev]),
                             "crowd_k2": {"before": c0, "after": c1} if c0 else None}
        print("%-32s −%5.2f | %+7.2f → %+7.2f      | %s | %s" % (
            ev, grid[idx[ev]], c0["max_dbtp"] if c0 else float("nan"), c1["max_dbtp"] if c1 else float("nan"),
            " ".join("%.2f→%.3g" % (t, f) for t, f in zip(v_target[ev], vf)), ", ".join(sorted(why[ev]))))
    for scene in M.SCENES:
        st0 = M.stats(M.each(bank, gains({ev: 0 for ev in events}), scene[1], a.repeats), a.margin)
        st1 = M.stats(M.each(bank, g, scene[1], a.repeats), a.margin)
        out["scenes"][scene[0]] = {"events": scene[1], "before": st0, "after": st1,
                                   "trims_db": {ev: grid[idx[ev]] for ev in scene[1]}}
        print("сцена %-48s макс %+.2f → %+.2f dBTP, выше 0: %d → %d из %d" % (
            scene[0], st0["max_dbtp"], st1["max_dbtp"], st0["over_0"], st1["over_0"], a.repeats))

    if a.verify_repeats and a.verify_repeats > a.repeats:
        print("\nПроверка на %d розыгрышах (тот же генератор):" % a.verify_repeats, flush=True)
        out["verify_repeats"] = a.verify_repeats
        out["verify"] = {"events": {}, "scenes": {}}
        for ev in out["events"]:
            st = M.stats(M.crowd(bank, g, ev, 2, a.verify_repeats), a.margin)
            out["verify"]["events"][ev] = st
            print("   толпа k=2 %-28s макс %+.2f dBTP, выше 0: %d, выше −%.1f: %d" % (
                ev, st["max_dbtp"], st["over_0"], a.margin, st["over_margin"]), flush=True)
        for scene in M.SCENES:
            st = M.stats(M.each(bank, g, scene[1], a.verify_repeats), a.margin)
            out["verify"]["scenes"][scene[0]] = st
            print("   сцена %-48s макс %+.2f dBTP, выше 0: %d, выше −%.1f: %d" % (
                scene[0], st["max_dbtp"], st["over_0"], a.margin, st["over_margin"]), flush=True)

    json.dump(out, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nзаписано:", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
