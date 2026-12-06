#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Перекалибровка `volume` в `sounds.json` Пакета 5 под банк Пакета 4.

Банк Пакета 4 пересобрал все 276 файлов: громкость каждого файла (LUFS-M) подогнана к паспорту
Пакета 2, но ударная (`imp`) и среднеквадратичная (`rms`) метрики у части файлов сдвинулись —
роли «удар», «деталь», «фон» калибровка Пакета 2 считала именно по ним. Пакет 5 добавляет
дальность (`attenuation_distance`), а она меняет уровень в референтной ситуации. Всё это уводит
часть событий за допуск Г5 (±3 дБ).

Шаг 1 — уровни (то же правило, что у калибровки Пакета 2: «в пределах 1 дБ не трогаем»):

    если слышимый уровень события в референтной ситуации сдвинулся относительно Пакета 2
    больше чем на `--trigger` (1 дБ), громкость всех записей события умножается на один
    множитель, возвращающий отклонение к отклонению Пакета 2 (`t_delta_final`);
    множитель ограничен так, чтобы ни одна запись не вышла за 0,05…1,0 и усиление
    f = volume × v_code не превысило 1,0.

Две оговорки:
  * события, которые калибровка Пакета 2 сама поставила на границу допуска (запас под «толпу»
    −3,0 дБ), возвращаются не на границу, а на `--edge` (0,25 дБ) внутрь неё: иначе округление
    громкости до трёх знаков выводит их за допуск;
  * запись, уже стоящая выше 1,0 (в Пакете 2 такая одна — `hive.detail_flow`, 2,437 при
    множителе кода 0,3), не поднимается выше прежнего.

Шаг 2 — запас под «толпу» и сцены (`--headroom`, алгоритм `calibration/scripts/p1_headroom.py`):
    после шага 1 у событий с несколькими файлами и у четырёх сцен проверяется пик суммы
    (k=2, задержки 0…50 мс, 4× передискретизация). Если пик выше `−margin` dBTP, громкость
    события уменьшается на минимальный трим с шагом 0,25 дБ — но не дальше окна Г5.

Пересчитываются только события, которые играют в коде (`used = True`): 137 из 213.
События в резерве (76) не трогаются. Уровни считаются той же моделью, что и гейт
(`g5_recheck.levels`), поэтому ограничения `clamp(f, 0, 1)` и `max(f, 1) × R` учтены точно.
Голоса Пакета 2 (29 событий `HiveVoices`) из шага 2 исключены: их перегруз — отчёт, а не гейт
(решение Пакета 2, п. 4).

Результат — множители в `p5_plan.RECAL` (заморожены в поставке). `--check` сверяет замороженные
множители с пересчитанными по банку.

Запуск (из каталога поставки):
    PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/recalibrate.py \
        --calib ../4110_p2/reports/calibration_after/heard_events.tsv \
        --bank /tmp/work/p5/src/main/resources/assets/carnis \
        --json /tmp/work/p5_sounds_pre.json --prev-bank /tmp/work/p4/src/main/resources/assets/carnis \
        --src /tmp/work/p5/src/main/java --headroom \
        --report reports/recalibration.txt --check
"""
import argparse
import csv
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import g5_recheck as G  # noqa: E402

V_MIN, V_MAX = 0.05, 1.0


def entry_volumes(sj, ev):
    """Громкости уникальных файлов события в порядке записей sounds.json."""
    seen, out = set(), []
    for e in sj[ev]["sounds"]:
        e = {"name": e} if isinstance(e, str) else e
        rel = e["name"].split(":", 1)[-1] + ".ogg"
        if rel in seen:
            continue
        seen.add(rel)
        out.append(float(e.get("volume", 1.0)))
    return out


def final_volumes(vols, k):
    """Громкости записей при множителе k — так же, как `p5_plan.build_sounds_json`."""
    return [round(v * k, 3) for v in vols]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--calib", required=True)
    ap.add_argument("--bank", required=True, help="банк Пакета 5 (файлы)")
    ap.add_argument("--json", help="sounds.json без перекалибровки (по умолчанию — из --bank)")
    ap.add_argument("--prev-bank", required=True, help="банк Пакета 4 с sounds.json Пакета 2")
    ap.add_argument("--trigger", type=float, default=1.0)
    ap.add_argument("--tol", type=float, default=3.0)
    ap.add_argument("--edge", type=float, default=0.25, help="отступ от границы допуска для событий на границе")
    ap.add_argument("--headroom", action="store_true", help="шаг 2: запас под «толпу» и сцены")
    ap.add_argument("--src", help="дерево Java (список голосов HiveVoices для шага 2)")
    ap.add_argument("--repeats", type=int, default=5000)
    ap.add_argument("--verify-repeats", type=int, default=20000)
    ap.add_argument("--margin", type=float, default=0.3, help="запас по пику суммы, dBTP")
    ap.add_argument("--step", type=float, default=0.25)
    ap.add_argument("--cap", type=float, default=3.0, help="предел трима, дБ")
    ap.add_argument("--seed", type=int, default=20261203)
    ap.add_argument("--out", help="записать множители в JSON")
    ap.add_argument("--check", action="store_true", help="сверить с p5_plan.RECAL")
    ap.add_argument("--report")
    a = ap.parse_args()

    rows = [r for r in csv.DictReader(open(a.calib, encoding="utf-8"), delimiter="\t") if r["source"] == "mod"]
    sj = json.load(open(a.json or os.path.join(a.bank, "sounds.json"), encoding="utf-8"))
    cache = {}
    new = G.event_rows(a.bank, rows, cache, sj_path=a.json)
    prev = G.event_rows(a.prev_bank, rows, cache)

    lines, fails = [], []

    def say(t="", flush=False):
        lines.append(t)
        print(t, flush=flush)

    def level(ev, k, vols):
        post = {"files": new[ev]["files"], "v_json": G.gmean(final_volumes(vols, k)), "radius": new[ev]["radius"]}
        return G.levels(rows_by_ev[ev], post, prev[ev])[4]

    rows_by_ev = {r["event"]: r for r in rows}
    say("Перекалибровка громкости под банк Пакета 5")
    say("банк: %s" % a.bank)
    say("sounds.json (до перекалибровки): %s" % (a.json or os.path.join(a.bank, "sounds.json")))
    say("прежний банк: %s" % a.prev_bank)
    say("")
    say("Шаг 1 — уровни. Правило: сдвиг уровня к Пакету 2 больше %.1f дБ → множитель возвращает отклонение" % a.trigger)
    say("Пакета 2; ни одна запись не выходит за %.2f…%.2f; события не в игре не трогаются;" % (V_MIN, V_MAX))
    say("события на границе допуска возвращаются на %.2f дБ внутрь неё." % a.edge)
    say("")
    say("%-38s %-4s %3s | %7s %7s %7s | %7s %7s %7s | %7s %7s | %s"
        % ("событие", "метр", "R", "Δметр", "Δрасст", "сдвиг", "П2", "до", "после", "v_json", "×", "примечание"))
    n_used = n_fix = n_cap = 0
    L = {}
    for r in rows:
        ev = r["event"]
        if r["used"] != "True" or not r["t_metric"] or new.get(ev) is None or prev.get(ev) is None:
            continue
        n_used += 1
        d_metric, d_gain, d_dist, was, now_pre, _ = G.levels(r, new[ev], prev[ev])
        shift = d_metric + d_gain + d_dist
        vols = entry_volumes(sj, ev)
        note, k = "", 1.0
        tgt = max(-(a.tol - a.edge), min(a.tol - a.edge, was))
        if abs(shift) > a.trigger:
            vmax, vmin = max(vols), min(vols)
            v_code = float(r["v_code"])
            k_lo = V_MIN / vmin
            k_hi = min(1.0 / (v_code * vmax), V_MAX / vmax if vmax <= V_MAX else 1.0)

            def at(k):
                return level(ev, k, vols) - tgt

            if k_hi <= k_lo or at(k_hi) <= 0.0:
                k, note = k_hi, "упёрлось в 1,0"
                n_cap += 1
            elif at(k_lo) >= 0.0:
                k, note = k_lo, "упёрлось в 0,05"
                n_cap += 1
            else:
                lo, hi = math.log10(k_lo), math.log10(k_hi)
                for _ in range(60):
                    mid = (lo + hi) / 2.0
                    if at(10.0 ** mid) < 0.0:
                        lo = mid
                    else:
                        hi = mid
                k = 10.0 ** ((lo + hi) / 2.0)
                if abs(tgt - was) > 1e-6:
                    note = "с границы допуска: %.2f → %.2f дБ" % (was, tgt)
        now = level(ev, k, vols)
        if abs(k - 1.0) > 1e-9:
            n_fix += 1
        if abs(shift) > 0.05 or abs(k - 1.0) > 1e-9:
            say("%-38s %-4s %3d | %+7.2f %+7.2f %+7.2f | %+7.2f %+7.2f %+7.2f | %7.3f %7.3f | %s"
                % (ev, r["t_metric"], new[ev]["radius"], d_metric, d_dist, shift, was, now_pre, now,
                   G.gmean(vols), G.gmean(final_volumes(vols, k)), note))
        L[ev] = {"k": k, "vols": vols, "now": now, "was": was, "pre": now_pre, "shift": shift, "note": note,
                 "role": r["role"], "metric": r["t_metric"], "radius": new[ev]["radius"]}
    say("")
    say("событий в игре: %d; громкость изменена у %d; упёрлись в ограничение: %d" % (n_used, n_fix, n_cap))
    worst = sorted(((abs(v["now"]), ev, v["now"]) for ev, v in L.items()), reverse=True)
    say("самое большое отклонение после шага 1: %s" % ", ".join("%s %+.2f" % (ev, v) for _, ev, v in worst[:6]))
    bad1 = [ev for _, ev, v in worst if abs(v) > a.tol]
    say("вне допуска ±%.1f дБ после шага 1: %d" % (a.tol, len(bad1)))
    for ev in bad1:
        say("  x %s: %+.2f дБ" % (ev, L[ev]["now"]))

    K = {ev: v["k"] for ev, v in L.items()}
    trimmed = {}
    if a.headroom:
        if not a.src:
            raise SystemExit("шаг 2 требует --src (дерево Java)")
        import p5_stack as PS  # добавляет в sys.path каталог calibration/scripts
        import scene_model as M
        import soundlab as S
        voice_ev = {ev for row_ in PS.voices(a.src).values() for ev in row_.values()}
        grid = [round(i * a.step, 2) for i in range(int(round(a.cap / a.step)) + 1)]
        top = len(grid) - 1
        v_code = {r["event"]: float(r["v_code"]) for r in rows}

        def files_of(ev):
            return [rel for rel, _ in PS.unique_entries(a.bank, ev, sj=sj)]

        KL = dict(K)  # множители шага 1; K ниже получит трим

        def volumes_of(ev, trim):
            k = round(KL.get(ev, 1.0) * 10.0 ** (-trim / 20.0), 4)
            return final_volumes(entry_volumes(sj, ev), k)

        def gains_of(ev, trim):
            return [min(max(v * v_code.get(ev, 1.0), 0.0), 1.0) for v in volumes_of(ev, trim)]

        # события-кандидаты: все с ≥ 2 файлами (кроме голосов) и все события сцен
        banks = sorted(ev for ev in sj if len(files_of(ev)) >= 2 and ev not in voice_ev)
        scene_events = sorted({ev for _, evs, _ in M.SCENES for ev in evs})
        events, skipped, bank = [], [], {}
        for ev in sorted(set(banks) | set(scene_events)):
            rows4 = []
            for rel in files_of(ev):
                x, sr, _ = S.decode(os.path.join(a.bank, "sounds", rel))
                if len(x) / sr > M.MAX_LEN_S:
                    skipped.append((ev, rel))
                    rows4 = None
                    break
                rows4.append(S._oversample(x.mean(axis=1), 1.0))
            if rows4:
                events.append(ev)
                bank[ev] = rows4
        say("")
        say("Шаг 2 — запас под «толпу» (k=2) и сцены. Модель `scene_model.py`: задержки 0…%d мс, %d розыгрышей,"
            % (M.SPREAD_MS, a.repeats))
        say("усиление clamp(v_json × v_code, 0, 1), пик суммы в dBTP. Трим с шагом %.2f дБ, пока пик не ниже −%.1f dBTP,"
            % (a.step, a.margin))
        say("но не дальше окна Г5. Голоса `HiveVoices` (%d событий) исключены — отчёт, не гейт." % len(voice_ev))
        for ev, rel in skipped:
            say("пропущено: %s — файл длиннее %.0f с (%s)" % (ev, M.MAX_LEN_S, rel))
        say("")

        def cap_of(ev):
            """Предел трима: отклонение не должно уйти за −(допуск − отступ)."""
            if ev not in L:
                return 0.0
            room = (a.tol - a.edge) + L[ev]["now"]
            return max(0.0, math.floor(room / a.step + 1e-9) * a.step) if room > 0 else 0.0

        memo = {}  # статистика детерминирована (генератор засеян на каждый вызов), повторы считаются один раз

        def crowd(ev, trim, repeats):
            key = (ev, trim, repeats)
            if key not in memo:
                memo[key] = M.stats(M.crowd({ev: bank[ev]}, {ev: gains_of(ev, trim)}, ev, 2, repeats, a.seed))
            return memo[key]

        def scene(evs, trims, repeats):
            key = (tuple(evs), tuple(sorted(trims.items())), repeats)
            if key not in memo:
                g = {ev: gains_of(ev, trims.get(ev, 0.0)) for ev in evs}
                memo[key] = M.stats(M.each({ev: bank[ev] for ev in evs}, g, evs, repeats, a.seed))
            return memo[key]

        def first_ok(lo, hi, ok):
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

        # A. «толпа» k=2
        t_a = {}
        for ev in events:
            if ev not in banks:
                t_a[ev] = 0
                continue
            hi = min(top, int(round(cap_of(ev) / a.step)))
            if crowd(ev, 0.0, a.repeats)["max_dbtp"] <= -a.margin:
                t_a[ev] = 0
                continue
            if hi == 0:
                t_a[ev] = 0
                say("   %-38s толпа k=2: трим невозможен (окно Г5), пик %+.2f dBTP"
                    % (ev, crowd(ev, 0.0, a.repeats)["max_dbtp"]))
                continue
            j = first_ok(0, hi, lambda j, ev=ev: crowd(ev, grid[j], a.repeats)["max_dbtp"] <= -a.margin)
            t_a[ev] = j
            say("   %-38s толпа k=2: трим −%.2f дБ, пик %+.2f → %+.2f dBTP"
                % (ev, grid[j], crowd(ev, 0.0, a.repeats)["max_dbtp"], crowd(ev, grid[j], a.repeats)["max_dbtp"]), flush=True)
        # B. сцены
        delta = {}
        for name, evs, _ks in M.SCENES:
            hi = min([top] + [int(round(cap_of(ev) / a.step)) for ev in evs])
            base_t = {ev: grid[min(t_a.get(ev, 0), int(round(cap_of(ev) / a.step)))] for ev in evs}
            j = first_ok(0, hi, lambda j, evs=evs, base_t=base_t: scene(evs, {ev: max(base_t[ev], grid[j]) for ev in evs}, a.repeats)["max_dbtp"] <= -a.margin)
            delta[name] = j
            say("   сцена «%s»: общий трим −%.2f дБ, пик %+.2f → %+.2f dBTP"
                % (name.split(":")[0], grid[j], scene(evs, base_t, a.repeats)["max_dbtp"],
                   scene(evs, {ev: max(base_t[ev], grid[j]) for ev in evs}, a.repeats)["max_dbtp"]), flush=True)
        # C. итоговый трим
        cap_idx = {ev: min(top, int(round(cap_of(ev) / a.step))) for ev in events}
        idx_of = {ev: min(max([t_a.get(ev, 0)] + [delta[name] for name, evs, _ in M.SCENES if ev in evs]), cap_idx[ev])
                  for ev in events}
        say("")
        say("Проверка на %d розыгрышах (тот же генератор). Если пик выше −%.1f dBTP, трим увеличивается на шаг,"
            % (a.verify_repeats, a.margin))
        say("пока хватает окна Г5.")
        ver, gate_bad = {}, []
        for ev in events:
            if ev not in banks:
                continue
            j = idx_of[ev]
            st = crowd(ev, grid[j], a.verify_repeats)
            while st["max_dbtp"] > -a.margin and j < cap_idx[ev]:
                j += 1
                st = crowd(ev, grid[j], a.verify_repeats)
                say("   %-38s толпа k=2: трим увеличен до −%.2f дБ, пик %+.2f dBTP" % (ev, grid[j], st["max_dbtp"]), flush=True)
            idx_of[ev] = j
            ver[ev] = st
        for name, evs, _ks in M.SCENES:
            st = scene(evs, {ev: grid[idx_of[ev]] for ev in evs}, a.verify_repeats)
            while st["max_dbtp"] > -a.margin and any(idx_of[ev] < cap_idx[ev] for ev in evs):
                for ev in evs:
                    if idx_of[ev] < cap_idx[ev]:
                        idx_of[ev] += 1
                st = scene(evs, {ev: grid[idx_of[ev]] for ev in evs}, a.verify_repeats)
                say("   сцена «%s»: трим увеличен до %s, пик %+.2f dBTP"
                    % (name.split(":")[0], ", ".join("−%.2f" % grid[idx_of[ev]] for ev in evs), st["max_dbtp"]), flush=True)
            ver[name] = st
        for ev in events:  # события, которым сцена добавила трим, перепроверяются «толпой»
            if ev in banks and crowd(ev, grid[idx_of[ev]], a.verify_repeats)["max_dbtp"] < ver[ev]["max_dbtp"]:
                ver[ev] = crowd(ev, grid[idx_of[ev]], a.verify_repeats)
        trimmed = {ev: grid[j] for ev, j in idx_of.items() if j > 0}
        for ev, t in trimmed.items():
            K[ev] = round(KL.get(ev, 1.0) * 10.0 ** (-t / 20.0), 4)
        say("")
        if trimmed:
            say("%-38s %7s | %-21s | %-21s | %s" % ("событие", "трим", "толпа k=2: до → после", "отклонение Г5: до → после", "запас по пику"))
            for ev, t in sorted(trimmed.items()):
                c0, c1 = crowd(ev, 0.0, a.repeats), crowd(ev, t, a.repeats)
                n0 = L[ev]["now"] if ev in L else float("nan")
                n1 = level(ev, K[ev], L[ev]["vols"]) if ev in L else float("nan")
                say("%-38s −%6.2f | %+7.2f → %+7.2f    | %+7.2f → %+7.2f        | %+.2f dBTP"
                    % (ev, t, c0["max_dbtp"], c1["max_dbtp"], n0, n1, -c1["max_dbtp"]))
        else:
            say("трим не потребовался ни одному событию")
        say("")
        say("Проверка на %d розыгрышах — итог:" % a.verify_repeats)
        for ev in events:
            if ev in banks:
                st = ver[ev]
                if st["max_dbtp"] > -a.margin or ev in trimmed:
                    say("   толпа k=2 %-32s макс %+.2f dBTP, выше 0: %d" % (ev, st["max_dbtp"], st["over_0"]))
                if st["over_0"] > 0:
                    gate_bad.append(ev)
        for name, evs, _ks in M.SCENES:
            st = ver[name]
            say("   сцена %-40s макс %+.2f dBTP, выше 0: %d" % (name.split(":")[0], st["max_dbtp"], st["over_0"]))
            if st["over_0"] > 0:
                gate_bad.append("сцена «%s»" % name.split(":")[0])
        say("событий «толпы» проверено: %d; сцен: %d; перегруз: %d" % (
            sum(1 for ev in events if ev in banks), len(M.SCENES), len(gate_bad)))
        for b in gate_bad:
            say("  x перегруз: " + b)
            fails.append("перегруз: " + b)
        for ev, t in trimmed.items():
            if ev in L:
                L[ev]["now"] = level(ev, K[ev], L[ev]["vols"])
                L[ev]["note"] = (L[ev]["note"] + "; " if L[ev]["note"] else "") + "запас под «толпу» −%.2f дБ" % t

    say("")
    worst = sorted(((abs(v["now"]), ev, v["now"]) for ev, v in L.items()), reverse=True)
    say("самое большое отклонение после перекалибровки: %s"
        % ", ".join("%s %+.2f" % (ev, v) for _, ev, v in worst[:6]))
    bad = [ev for _, ev, v in worst if abs(v) > a.tol]
    say("вне допуска ±%.1f дБ после перекалибровки: %d" % (a.tol, len(bad)))
    for ev in bad:
        say("  x %s: %+.2f дБ" % (ev, L[ev]["now"]))
        fails.append("%s: %.2f дБ" % (ev, L[ev]["now"]))

    table = {ev: {"k": round(K[ev], 4), "v_old": round(G.gmean(v["vols"]), 3),
                  "v_new": round(G.gmean(final_volumes(v["vols"], K[ev])), 3),
                  "shift_db": round(v["shift"], 2), "was": round(v["was"], 2), "before": round(v["pre"], 2),
                  "after": round(v["now"], 2), "trim_db": trimmed.get(ev, 0.0), "note": v["note"]}
             for ev, v in L.items() if abs(K[ev] - 1.0) > 1e-9}
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(table, fh, ensure_ascii=False, indent=1, sort_keys=True)
            fh.write("\n")
        say("множители: %s (%d событий)" % (a.out, len(table)))

    if a.check:
        import p5_plan as P
        say("")
        say("Сверка с p5_plan.RECAL (заморожено в поставке):")
        bad = 0
        for ev, t in sorted(table.items()):
            if ev not in P.RECAL:
                say("  x %s: множителя нет в p5_plan.RECAL" % ev)
                bad += 1
                continue
            dk = 20.0 * math.log10(P.RECAL[ev] / t["k"])
            if abs(dk) > 0.05:
                say("  x %s: в плане %.4f, по банку %.4f (%+.3f дБ)" % (ev, P.RECAL[ev], t["k"], dk))
                bad += 1
        for ev in sorted(set(P.RECAL) - set(table)):
            say("  x %s: есть в p5_plan.RECAL, но по банку множитель не нужен" % ev)
            bad += 1
        say("  совпало событий: %d из %d; расхождений: %d" % (len(table) - bad, len(table), bad))
        if a.headroom:
            for ev, t in sorted(P.RECAL_TRIM_DB.items()):
                got = trimmed.get(ev, 0.0)
                if abs(got - t) > 1e-9:
                    say("  x %s: трим запаса в плане %.2f дБ, по банку %.2f дБ" % (ev, t, got))
                    bad += 1
            extra = sorted(set(trimmed) - set(P.RECAL_TRIM_DB))
            for ev in extra:
                say("  x %s: трим запаса %.2f дБ не записан в p5_plan.RECAL_TRIM_DB" % (ev, trimmed[ev]))
                bad += 1
            say("  трим запаса: %s" % (", ".join("%s −%.2f дБ" % kv for kv in sorted(P.RECAL_TRIM_DB.items())) or "нет"))
        if bad:
            fails.append("p5_plan.RECAL расходится с банком (%d)" % bad)
    say("")
    say("ИТОГ: %s" % ("перекалибровка даёт допуск Г5, перегруза нет" if not fails else "ПРОВАЛОВ %d" % len(fails)))
    text = "\n".join(lines) + "\n"
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write(text)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
