#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Шов петель Пакета 3: непрерывность сигнала и уровня на переходе «конец → начало».

    PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/loop_seam_report.py \
        --old <банк Пакета 2> --new <банк Пакета 3> [--report reports/loop_seam.txt]

Петли берутся из манифеста синтеза (`loop > 0`): девять фоновых петель по 120 с и три
`hive_pulse` по 13 с. Для каждого файла и каждого банка:

  * «щелчок» — RMS первой разности на стыке (последние K отсчётов + первые K) к RMS первой
    разности по всему файлу; 1,0 — стык не отличить от любого другого места;
  * «пик» — максимум |вторая разность| на стыке к 99,99-му перцентилю по файлу;
  * «лок.» — максимум |вторая разность| в ±32 отсчётах от стыка к RMS второй разности
    в соседних ±4096 отсчётах (для гладкого сигнала 2–4; одиночный скачок даёт десятки);
  * шаг уровня на стыке в полосах 30–120 и 400–4000 Гц (окна 0,5 с, Ханн) против шагов
    между соседними окнами внутри файла: величина шага, его процентиль, максимум внутри
    файла и размах уровня по файлу;
  * «ВЧ» — энергия полосы 2–8 кГц в окне 10 мс вокруг стыка (петля считается периодической,
    фильтр применяется по кругу): дБ от медианы окон файла, процентиль и максимум файла;
  * первые и последние 8 с файла: отклонение уровня полос (окна 1 с) от медианы файла.

Сводка печатается отдельно по девяти длинным петлям.
"""
import argparse
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
import soundlab  # noqa: E402

try:
    from synth import manifest as M
    LOOPS = [rel for rel, (_fn, kw) in M.MANIFEST.items() if float(kw.get("loop") or 0) > 0]
except Exception:  # манифест синтеза недоступен — фиксированный список
    LOOPS = ["amb/hive_ambient_01.ogg", "amb/hive_ambient_02.ogg", "amb/hive_ambient_03.ogg",
             "amb/hive_ambient_close_01.ogg", "amb/hive_ambient_close_02.ogg",
             "hive/amb_core.ogg", "hive/amb_deep.ogg", "hive/amb_surface.ogg", "hive/amb_threshold.ogg",
             "amb/hive_pulse_01.ogg", "amb/hive_pulse_02.ogg", "amb/hive_pulse_03.ogg"]

BANDS = [(30, 120), (400, 4000)]
K = 4096
WIN = 0.5
W10 = 441           # 10 мс
out = []


def say(line=""):
    print(line)
    out.append(line)


def band_levels(x, sr, w):
    m = len(x) // w
    f = np.fft.rfftfreq(w, 1.0 / sr)
    hann = np.hanning(w)
    res = []
    for lo, hi in BANDS:
        lv = np.empty(m)
        for i in range(m):
            p = np.abs(np.fft.rfft(x[i * w:(i + 1) * w] * hann)) ** 2
            lv[i] = 10 * np.log10(p[(f >= lo) & (f < hi)].sum() + 1e-20)
        res.append(lv)
    return res


def one(job):
    root, rel = job
    x, sr, _ = soundlab.decode(os.path.join(root, rel))
    x = x.mean(axis=1).astype(np.float64)
    n = len(x)
    d1 = np.diff(x)
    d2 = np.diff(x, 2)
    j = np.concatenate([x[-K:], x[:K]])
    j1 = np.diff(j)
    j2 = np.diff(j, 2)
    click = float(np.sqrt(np.mean(j1 ** 2)) / (np.sqrt(np.mean(d1 ** 2)) + 1e-20))
    peak = float(np.max(np.abs(j2)) / (np.percentile(np.abs(d2), 99.99) + 1e-20))
    mid = K - 1
    loc = np.concatenate([np.abs(j2[:mid - 32]), np.abs(j2[mid + 32:])])
    local = float(np.max(np.abs(j2[mid - 32:mid + 32])) / (np.sqrt(np.mean(loc ** 2)) + 1e-20))
    steps = []
    for lv in band_levels(x, sr, int(WIN * sr)):
        inside = np.abs(np.diff(lv))
        step = float(lv[0] - lv[-1])
        steps.append((step, float((inside < abs(step)).mean() * 100.0), float(inside.max()), float(lv.max() - lv.min())))
    # ВЧ: полоса 2–8 кГц по кругу
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1.0 / sr)
    X[(f < 2000.0) | (f > 8000.0)] = 0.0
    y = np.fft.irfft(X, n)
    ej = 10 * np.log10(np.mean(np.concatenate([y[-W10 // 2:], y[:W10 // 2]]) ** 2) + 1e-20)
    m = n // W10
    lv = 10 * np.log10((y[:m * W10].reshape(m, W10) ** 2).mean(axis=1) + 1e-20)
    med = float(np.median(lv))
    hf = (float(ej - med), float((lv < ej).mean() * 100.0), float(lv.max() - med))
    # первые и последние 8 с (окна 1 с)
    ends = []
    for lv1 in band_levels(x, sr, sr):
        d = lv1 - np.median(lv1)
        ends.append((d[:8].copy(), d[-8:].copy()))
    return rel, n / sr, click, peak, local, steps, hf, ends


def fmt_row(rel, dur, click, peak, local, steps, hf):
    return ("%-30s | %3.0f | %6.3f | %5.2f | %5.2f | %+5.1f %5.1f%% %5.1f %5.1f | %+5.1f %5.1f%% %5.1f %5.1f | %+5.1f %5.1f%% %+5.1f"
            % (rel, dur, click, peak, local,
               steps[0][0], steps[0][1], steps[0][2], steps[0][3],
               steps[1][0], steps[1][1], steps[1][2], steps[1][3],
               hf[0], hf[1], hf[2]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--report")
    a = ap.parse_args()
    say("Шов петель: старый банк %s" % a.old)
    say("            новый банк  %s" % a.new)
    say("окна %.1f с (Ханн); K = %d отсчётов; «пик» — |d2| на стыке к 99,99-му перцентилю файла; «лок.» — |d2| в ±32 отсчётах к RMS d2 в ±4096;" % (WIN, K))
    say("шаг уровня на стыке: дБ, процентиль среди шагов внутри файла, максимум внутри файла, размах уровня по файлу; «ВЧ» — полоса 2–8 кГц в окне 10 мс вокруг стыка: дБ от медианы окон, процентиль, максимум файла")
    res = {}
    with ProcessPoolExecutor(max_workers=4) as ex:
        for name, root in (("старый", a.old), ("новый", a.new)):
            rows = list(ex.map(one, [(root, r) for r in LOOPS]))
            res[name] = rows
            say()
            say("банк: %s (%s)" % (name, root))
            say("файл                           | с   | щелчок | пик   | лок.  | 30–120 Гц: шаг, проц., макс, размах | 400–4000 Гц: шаг, проц., макс, размах | ВЧ: дБ, проц., макс")
            for r in rows:
                say(fmt_row(*r[:7]))
    say()
    say("Первые и последние 8 с (новый банк): отклонение уровня полос от медианы файла, дБ, окна 1 с")
    for rel, _dur, _c, _p, _l, _s, _h, ends in res["новый"]:
        if "hive_pulse" in rel:
            continue
        say("%s" % rel)
        for bi, (lo, hi) in enumerate(BANDS):
            say("  %4d–%-4d Гц  начало: %s" % (lo, hi, " ".join("%+5.1f" % v for v in ends[bi][0])))
            say("               конец:  %s" % " ".join("%+5.1f" % v for v in ends[bi][1]))
    say()
    say("Сводка по девяти длинным петлям (без hive_pulse)")
    for name in ("старый", "новый"):
        rows = [r for r in res[name] if "hive_pulse" not in r[0]]
        say("  %s банк:" % name)
        for bi, band in enumerate(("30–120 Гц", "400–4000 Гц")):
            st = [r[5][bi] for r in rows]
            say("    %s: шаг на стыке от %+.1f до %+.1f дБ; процентиль от %.0f до %.0f %%; максимум шага внутри файла от %.1f до %.1f дБ; размах уровня от %.1f до %.1f дБ"
                % (band, min(s[0] for s in st), max(s[0] for s in st), min(s[1] for s in st), max(s[1] for s in st),
                   min(s[2] for s in st), max(s[2] for s in st), min(s[3] for s in st), max(s[3] for s in st)))
        hf = [r[6] for r in rows]
        say("    ВЧ 2–8 кГц на стыке: от %+.1f до %+.1f дБ от медианы; процентиль от %.0f до %.0f %%; максимум файла от %+.1f до %+.1f дБ"
            % (min(h[0] for h in hf), max(h[0] for h in hf), min(h[1] for h in hf), max(h[1] for h in hf), min(h[2] for h in hf), max(h[2] for h in hf)))
        say("    «лок.»: от %.2f до %.2f; «пик»: от %.2f до %.2f" % (min(r[4] for r in rows), max(r[4] for r in rows), min(r[3] for r in rows), max(r[3] for r in rows)))
    if a.report:
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
