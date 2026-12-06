"""Шов петель Пакета 7: непрерывность сигнала и уровня на переходе «конец → начало».

    PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/loop_seam_report.py \
        --old <банк Пакета 6> --new <банк Пакета 7> [--report reports/loop_seam.txt]

Петли берутся из манифеста синтеза (`loop > 0`): девять фоновых петель по 120 с (Пакет 4) и
две новые петли слоя охоты `hive/hunt_pulse_01..02` по 8 с (Пакет 7). `hive_pulse_01..03` (13 с)
петлями не являются (`stream: false` в `sounds.json`, план §11) и в отчёт не входят. Для каждого
файла и каждого банка:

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

Сводка печатается отдельно по девяти длинным петлям (их файлы в Пакете 7 не менялись —
проверяется побайтно) и по двум петлям слоя охоты. Гейт для коротких петель: «щелчок» ≤ 2,0,
«пик» ≤ 2,0, «лок.» ≤ 8,0 (худшая из длинных петель Пакета 4 — 7,25), шаг уровня на стыке и ВЧ
не больше максимума внутри файла. Код возврата 1 — гейт не пройден.
"""
import argparse
import hashlib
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
             "hive/amb_core.ogg", "hive/amb_deep.ogg", "hive/amb_surface.ogg", "hive/amb_threshold.ogg"]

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
    if not os.path.isfile(os.path.join(root, rel)):
        return None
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
    fails = []
    long_loops = [r for r in LOOPS if "hunt_pulse" not in r and "hive_pulse" not in r]
    short_loops = [r for r in LOOPS if "hunt_pulse" in r]
    say("Шов петель: старый банк %s" % a.old)
    say("            новый банк  %s" % a.new)
    say("петель в манифесте: %d длинных, %d коротких (слой охоты)" % (len(long_loops), len(short_loops)))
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
                if r is not None:
                    say(fmt_row(*r[:7]))
    say()
    say("Первые и последние 8 с (новый банк): отклонение уровня полос от медианы файла, дБ, окна 1 с")
    for rel, _dur, _c, _p, _l, _s, _h, ends in res["новый"]:
        if rel not in long_loops:
            continue
        say("%s" % rel)
        for bi, (lo, hi) in enumerate(BANDS):
            say("  %4d–%-4d Гц  начало: %s" % (lo, hi, " ".join("%+5.1f" % v for v in ends[bi][0])))
            say("               конец:  %s" % " ".join("%+5.1f" % v for v in ends[bi][1]))
    say()
    say("Сводка по девяти длинным петлям")
    for name in ("старый", "новый"):
        rows = [r for r in res[name] if r is not None and r[0] in long_loops]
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
    say()
    say("Девять длинных петель: файлы не менялись")
    changed = []
    for rel in long_loops:
        p0, p1 = os.path.join(a.old, rel), os.path.join(a.new, rel)
        if not os.path.isfile(p0) or not os.path.isfile(p1):
            changed.append("%s: файла нет" % rel)
            continue
        h0 = hashlib.sha256(open(p0, "rb").read()).hexdigest()
        h1 = hashlib.sha256(open(p1, "rb").read()).hexdigest()
        if h0 != h1:
            changed.append("%s: %s → %s" % (rel, h0[:12], h1[:12]))
    say("  %d файлов побайтно совпадают со старым банком" % (len(long_loops) - len(changed)))
    for x in changed:
        say("  x " + x)
        fails.append(x)

    say()
    say("Петли слоя охоты (новый банк): гейт")
    new_rows = {r[0]: r for r in res["новый"] if r is not None}
    old_rows = {r[0]: r for r in res["старый"] if r is not None}
    say("  файл                       | щелчок | пик   | лок.  | 30–120 Гц: шаг / макс внутри | 400–4000 Гц: шаг / макс внутри | ВЧ: дБ / макс файла")
    for rel in short_loops:
        if rel not in new_rows:
            say("  x %s: файла нет в новом банке" % rel)
            fails.append("%s: файла нет" % rel)
            continue
        if rel in old_rows:
            say("  x %s: файл уже был в старом банке" % rel)
            fails.append("%s: файл уже был в старом банке" % rel)
        _rel, dur, click, peak, local, steps, hf, _ends = new_rows[rel]
        say("  %-26s | %6.3f | %5.2f | %5.2f | %+6.1f / %6.1f               | %+6.1f / %6.1f                 | %+5.1f / %+5.1f"
            % (rel, click, peak, local, steps[0][0], steps[0][2], steps[1][0], steps[1][2], hf[0], hf[2]))
        for name, value, limit in (("щелчок", click, 2.0), ("пик", peak, 2.0), ("лок.", local, 8.0)):
            if value > limit:
                say("  x %s: %s %.2f > %.2f" % (rel, name, value, limit))
                fails.append("%s: %s %.2f > %.2f" % (rel, name, value, limit))
        for bi, band in enumerate(("30–120 Гц", "400–4000 Гц")):
            if abs(steps[bi][0]) > steps[bi][2]:
                say("  x %s: шаг %s на стыке %.1f дБ больше максимума внутри файла %.1f дБ"
                    % (rel, band, abs(steps[bi][0]), steps[bi][2]))
                fails.append("%s: шаг %s на стыке больше максимума внутри файла" % (rel, band))
        if hf[0] > hf[2]:
            say("  x %s: ВЧ на стыке %+.1f дБ выше максимума файла %+.1f дБ" % (rel, hf[0], hf[2]))
            fails.append("%s: ВЧ на стыке выше максимума файла" % rel)
    say()
    say("ИТОГ: %s" % ("ШОВЫ В ПОРЯДКЕ" if not fails else "ПРОВАЛОВ %d" % len(fails)))
    for x in fails:
        say("  x " + x)
    if a.report:
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write("\n".join(out) + "\n")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
