#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Гейт Г5 на банке Пакета 7 и его `sounds.json`: слышимый уровень события в референтной ситуации.

Калибровка Пакета 2 (`4110_p2/reports/calibration_after/heard_events.tsv`) даёт по каждому событию
референтную ситуацию (NONPOS / FEET / BLOCK / MELEE / FRONT4 / BEHIND), множитель кода `v_code`,
метрику роли (`imp` / `rms` / `lufs`) и отклонение от цели `t_delta_final` на банке Пакета 2.

Модель тракта 1.20.1 (проверена по `SoundEngine.play`, `AbstractSoundInstance`, `Channel.linearAttenuation`):
    f      = v_json × v_code                      (AbstractSoundInstance.getVolume)
    radius = max(f, 1) × attenuation_distance     (SoundEngine.play: Math.max(f, 1.0F) * sound.getAttenuationDistance())
    gain   = clamp(f × громкость категории, 0, 1) (SoundEngine.calculateVolume)
    dist   = max(1 − d / radius, 0)               (AL_LINEAR_DISTANCE_CLAMPED, ref 0, rolloff 1)
Слышимый уровень в ситуации — метрика файла + 20·lg(clamp(f)) + 20·lg(dist) + панорама.

Пакет 7 не меняет громкости и дальности прежних событий. 77 событий убраны из мода
(чистка резерва и `hive.block_place`) — они в отчёте помечены «удалено Пакетом 7» и в гейт не
входят. 13 новых событий в калибровке не значатся — их уровни проверяет `levels.py`
(отчёт `reports/levels.txt`).

Скрипт прибавляет к `t_delta_final`:
    Δ_метрики + Δ_громкости + Δ_расстояния.
Гейт: у всех событий, которые играют в коде (`used = True`), |отклонение| ≤ `--tol` (3 дБ, как Г5).

Запуск (из каталога поставки):
    PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/g5_recheck.py \
        --calib ../4110_p2/reports/calibration_after/heard_events.tsv \
        --bank /tmp/work/p7_tree/src/main/resources/assets/carnis \
        --prev-bank /tmp/work/p7_ref/src/main/resources/assets/carnis \
        --report reports/g5_recheck.txt
"""
import argparse
import csv
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
sys.path.insert(0, HERE)
import p7_plan as P  # noqa: E402

EYE = 1.62
SIT_D = {
    "NONPOS": None,
    "FEET": EYE,
    "BLOCK": math.hypot(1.5, 1.0),
    "MELEE": math.hypot(2.0, EYE),
    "FRONT4": math.hypot(4.0, EYE),
    "SIDE4": math.hypot(4.0, EYE),
    "BACK4": math.hypot(4.0, EYE),
    "BEHIND": math.hypot(2.5, EYE - 0.6),
}
COL = {"imp": "impact", "rms": "rms", "lufs": "lufs_m"}
IDX = {"rms": 0, "impact": 1, "lufs_m": 2}
DEFAULT_RADIUS = 16


def dist_db(sit, f, radius):
    """Затухание по расстоянию, дБ. NONPOS — относительный источник без затухания."""
    d = SIT_D[sit]
    if d is None:
        return 0.0
    r = radius * max(f, 1.0)
    return 20.0 * math.log10(max(1.0 - d / r, 1e-9))


def gain_db(f):
    """Усиление источника, дБ: clamp(f, 0, 1) — громкость категории принята равной 1."""
    return 20.0 * math.log10(min(max(f, 1e-6), 1.0))


def gmean(xs):
    return 10.0 ** (sum(math.log10(max(x, 1e-6)) for x in xs) / len(xs))


def file_metrics(path, cache):
    """(rms, imp, lufs_m) файла — те же формулы, что в calibration/scripts/final_tables.py."""
    if path in cache:
        return cache[path]
    import numpy as np
    import soundlab as S
    x, sr, _ = S.decode(path)
    x1 = x.mean(axis=1).astype(np.float64)
    n = max(1, int(0.05 * sr))
    c = np.concatenate([[0.0], np.cumsum(x1 ** 2)])
    if len(x1) > n:
        imp = 10.0 * math.log10(float((c[n:] - c[:-n]).max()) / n + 1e-20)
    else:
        imp = 10.0 * math.log10(float((x1 ** 2).mean()) + 1e-20)
    rms = 10.0 * math.log10(float((x1 ** 2).mean()) + 1e-20)
    lufs = S.loudness(x, sr)["lufs_m_max"]
    cache[path] = (rms, imp, lufs)
    return cache[path]


def event_rows(bank, rows, cache, sj_path=None):
    """По событиям калибровки: метрики по уникальным файлам банка, дальность, громкость.

    `sj_path` — взять громкости и дальности из другого `sounds.json` (файлы — из `bank`).
    """
    sj = json.load(open(sj_path or os.path.join(bank, "sounds.json"), encoding="utf-8"))
    out = {}
    for r in rows:
        ev = r["event"]
        if ev not in sj:
            out[ev] = None
            continue
        seen, files, vols, radii = set(), [], [], set()
        for e in sj[ev]["sounds"]:
            e = {"name": e} if isinstance(e, str) else e
            rel = e["name"].split(":", 1)[-1] + ".ogg"
            radii.add(int(e.get("attenuation_distance", DEFAULT_RADIUS)))
            if rel in seen:
                continue
            seen.add(rel)
            path = os.path.join(bank, "sounds", rel)
            if not os.path.isfile(path):
                out[ev] = None
                break
            files.append(file_metrics(path, cache))
            vols.append(float(e.get("volume", 1.0)))
        else:
            if len(radii) != 1:
                raise SystemExit("%s: разная дальность у записей одного события: %s" % (ev, sorted(radii)))
            out[ev] = {"files": files, "v_json": gmean(vols), "radius": radii.pop()}
    return out


def levels(calib_row, new, prev=None):
    """Отклонение события от цели: (Δметрики, Δгромкости, Δрасстояния, П2, стало, прежний банк).

    База отсчёта — банк Пакета 2 с итоговыми громкостями калибровки (`t_v_json_final`) и
    дальностью 16: `t_delta_final` уже содержит отклонение на нём. Если задан прежний банк,
    его отклонение считается от той же базы, а дельты — уже между прежним банком и новым.
    """
    r = calib_row
    v_code = float(r["v_code"])
    idx = IDX[COL[r["t_metric"]]]
    m_old = float(r[COL[r["t_metric"]]])
    m_new = sum(x[idx] for x in new["files"]) / len(new["files"])
    f0, r0 = float(r["t_v_json_final"]) * v_code, DEFAULT_RADIUS
    f_new, r_new = new["v_json"] * v_code, new["radius"]
    was = float(r["t_delta_final"])
    if prev is None:
        d_metric = m_new - m_old
        d_gain = gain_db(f_new) - gain_db(f0)
        d_dist = dist_db(r["sit"], f_new, r_new) - dist_db(r["sit"], f0, r0)
        return d_metric, d_gain, d_dist, was, was + d_metric + d_gain + d_dist, None
    m_prev = sum(x[idx] for x in prev["files"]) / len(prev["files"])
    f_prev, r_prev = prev["v_json"] * v_code, prev["radius"]
    now_prev = (was + (m_prev - m_old) + (gain_db(f_prev) - gain_db(f0))
                + (dist_db(r["sit"], f_prev, r_prev) - dist_db(r["sit"], f0, r0)))
    d_metric = m_new - m_prev
    d_gain = gain_db(f_new) - gain_db(f_prev)
    d_dist = dist_db(r["sit"], f_new, r_new) - dist_db(r["sit"], f_prev, r_prev)
    return d_metric, d_gain, d_dist, was, now_prev + d_metric + d_gain + d_dist, now_prev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--calib", required=True)
    ap.add_argument("--bank", required=True, help="каталог assets/carnis (sounds.json + sounds/)")
    ap.add_argument("--prev-bank", help="прежний банк (для сравнения «было → стало»)")
    ap.add_argument("--tol", type=float, default=3.0)
    ap.add_argument("--all", action="store_true", help="печатать все события, а не только изменившиеся")
    ap.add_argument("--report")
    a = ap.parse_args()

    rows = [r for r in csv.DictReader(open(a.calib, encoding="utf-8"), delimiter="\t") if r["source"] == "mod"]
    cache = {}
    new = event_rows(a.bank, rows, cache)
    prev = event_rows(a.prev_bank, rows, cache) if a.prev_bank else None

    lines, fails = [], []

    def say(t=""):
        lines.append(t)

    say("Гейт Г5: слышимый уровень событий на банке %s" % a.bank)
    removed = set(P.REMOVED_EVENTS)
    say("калибровка: %s" % a.calib)
    say("прежний банк: %s" % (a.prev_bank or "—"))
    say("допуск: ±%.1f дБ от цели роли; событий в калибровке: %d (в игре %d)"
        % (a.tol, len(rows), sum(1 for r in rows if r["used"] == "True")))
    say("столбцы: Δметр — средняя метрика файлов события к прежнему банку; Δгромк — громкость sounds.json × множитель кода;")
    say("        Δрасст — дальность attenuation_distance; П2 — отклонение на банке Пакета 2; П5 — на прежнем банке;")
    say("        запас — сколько осталось до допуска. Печатаются изменившиеся события и события ближе 1 дБ к границе.")
    say("")
    say("%-38s %-7s %-4s %3s %3s | %7s %7s %7s | %7s %7s %7s | %7s"
        % ("событие", "сит.", "метр", "R", "ф", "Δметр", "Δгромк", "Δрасст", "П2", "П5", "стало", "запас"))
    used_bad, used_n, changed, near_n, worst = [], 0, 0, 0, []
    for r in rows:
        ev = r["event"]
        if ev in removed:
            say("%-38s — удалено Пакетом 7 (в гейт не входит)" % ev)
            continue
        if new.get(ev) is None:
            say("%-38s — файлов события нет в банке" % ev)
            if r["used"] == "True":
                fails.append("%s: нет файлов" % ev)
            continue
        if not r["t_metric"]:
            say("%-38s — цели нет (роль «%s»), уровень не проверяется" % (ev, r["role"]))
            continue
        d_metric, d_gain, d_dist, was, now, now_prev = levels(r, new[ev], prev.get(ev) if prev else None)
        touched = abs(d_metric) > 0.01 or abs(d_gain) > 0.01 or abs(d_dist) > 0.01
        near = abs(now) >= a.tol - 1.0
        if touched:
            changed += 1
        if near:
            near_n += 1
        if a.all or touched or near:
            say("%-38s %-7s %-4s %3d %3d | %+7.2f %+7.2f %+7.2f | %+7.2f %7s %+7.2f | %+7.2f"
                % (ev, r["sit"], r["t_metric"], new[ev]["radius"], len(new[ev]["files"]), d_metric, d_gain, d_dist,
                   was, "—" if now_prev is None else "%+.2f" % now_prev, now, a.tol - abs(now)))
        if r["used"] == "True":
            used_n += 1
            worst.append((abs(now), ev, now))
            if abs(now) > a.tol:
                used_bad.append((ev, now))
    say("")
    worst.sort(reverse=True)
    say("событий в игре: %d (удалено Пакетом 7: %d); вне допуска ±%.1f дБ: %d; уровень изменился "
        "(больше 0,01 дБ) у %d событий; ближе 1 дБ к границе: %d"
        % (used_n, sum(1 for r in rows if r["event"] in removed), a.tol, len(used_bad), changed, near_n))
    say("самое большое отклонение: %s" % ", ".join("%s %+.2f" % (ev, v) for _, ev, v in worst[:6]))
    say("события без файлов в банке: %d" % sum(1 for v in new.values() if v is None))
    if used_bad:
        for ev, v in used_bad:
            say("  x %s: %+.2f дБ" % (ev, v))
            fails.append("%s: %+.2f дБ" % (ev, v))
    say("")
    say("ИТОГ: %s" % ("Г5 ВЫПОЛНЕН — вне допуска 0" if not fails else "ПРОВАЛОВ %d" % len(fails)))
    text = "\n".join(lines) + "\n"
    if a.report:
        os.makedirs(os.path.dirname(os.path.abspath(a.report)), exist_ok=True)
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
