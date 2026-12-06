#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Отчёт по вариантам Пакета 5: каждый вариант против своего исходного файла.

Вариант — тот же рецепт с другим зерном. Отчёт отвечает на три вопроса:
  1. уровень: LUFS-M, ударная метрика (imp), RMS и пик варианта против исходника
     (у варианта паспорт исходника, поэтому LUFS-M должна совпасть, а imp/RMS — быть рядом);
  2. характер: длительность, спектральный центроид, доля ниже 150 Гц;
  3. «другой дубль»: вариант не должен быть копией исходника. Меры:
       ncc   — максимум нормированной взаимной корреляции волны (со сдвигом до ±50 мс);
       env   — корреляция огибающих (RMS в окнах 10 мс);
       spec  — средняя разность лог-спектров (дБ) в полосе 100–8000 Гц.
     Для сравнения печатаются те же меры у пар «файл ↔ файл» внутри событий, где варианты
     уже были в банке Пакета 4 (эталон «разные дубли одного звука»).

Гейт: вариант отличается от исходника (ncc < NccMax), не тише и не громче исходника по
ударной метрике больше чем на ImpTol дБ, LUFS-M — в пределах LufsTol, длительность — DurTol.

Запуск (из каталога поставки):
    PATH=/tmp/bin:$PATH PYTHONPATH=/tmp/pylibs python3 scripts/variant_report.py \
        --src-bank /home/user/carnis-hub/03-sound/sounds --new-bank /home/user/carnis-hub/.work/p5/sounds \
        --sounds-json /tmp/work/p4/src/main/resources/assets/carnis/sounds.json \
        --report reports/variants.txt
"""
import argparse
import json
import math
import os
import sys

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "scripts", "synth"))
import soundlab as S  # noqa: E402
from variants_p5 import variant_rows  # noqa: E402

NCC_MAX = 0.60        # выше — вариант слишком похож на исходник (копия со сдвигом)
IMP_TOL_DB = 3.0
RMS_TOL_DB = 2.5
LUFS_TOL_DB = 0.30
DUR_TOL_S = 0.03


def load(path):
    x, sr, _ = S.decode(path)
    return x.mean(axis=1).astype(np.float64), sr


def metrics(x, sr):
    n = max(1, int(0.05 * sr))
    c = np.concatenate([[0.0], np.cumsum(x ** 2)])
    if len(x) > n:
        imp = 10.0 * math.log10(float((c[n:] - c[:-n]).max()) / n + 1e-20)
    else:
        imp = 10.0 * math.log10(float((x ** 2).mean()) + 1e-20)
    rms = 10.0 * math.log10(float((x ** 2).mean()) + 1e-20)
    f, p = signal.welch(x, fs=sr, nperseg=min(8192, max(256, len(x))), window="hann")
    tot = float(p.sum())
    cent = float((f * p).sum() / max(tot, 1e-30))
    sub = 100.0 * float(p[f < 150.0].sum()) / max(tot, 1e-30)
    return {"imp": imp, "rms": rms, "cent": cent, "sub": sub, "dur": len(x) / sr,
            "peak": 20.0 * math.log10(max(float(np.abs(x).max()), 1e-12))}


def ncc(a, b, sr, max_lag_s=0.05):
    n = min(len(a), len(b))
    a, b = a[:n], b[:n]
    c = signal.correlate(a, b, mode="full", method="fft")
    mid = n - 1
    lag = int(max_lag_s * sr)
    seg = c[mid - lag:mid + lag + 1]
    return float(np.max(np.abs(seg)) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-30))


def envelope(x, sr, win_s=0.01):
    w = max(1, int(win_s * sr))
    k = len(x) // w
    return np.sqrt(np.mean(x[:k * w].reshape(k, w) ** 2, axis=1) + 1e-20)


def spec_db(x, sr):
    f, t, Z = signal.spectrogram(x, fs=sr, nperseg=1024, noverlap=768, window="hann", mode="magnitude")
    band = (f >= 100) & (f <= 8000)
    m = 20.0 * np.log10(Z[band] + 1e-9)
    return m - m.max()


def pair(a_path, b_path):
    a, sr = load(a_path)
    b, _ = load(b_path)
    ea, eb = envelope(a, sr), envelope(b, sr)
    k = min(len(ea), len(eb))
    env = float(np.corrcoef(ea[:k], eb[:k])[0, 1]) if k > 2 else 1.0
    sa, sb = spec_db(a, sr), spec_db(b, sr)
    t = min(sa.shape[1], sb.shape[1])
    spec = float(np.mean(np.abs(sa[:, :t] - sb[:, :t])))
    return ncc(a, b, sr), env, spec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src-bank", required=True)
    ap.add_argument("--new-bank", required=True)
    ap.add_argument("--sounds-json", required=True, help="sounds.json банка-источника (для эталонных пар)")
    ap.add_argument("--report")
    a = ap.parse_args()
    lines, fails = [], []

    def say(t=""):
        lines.append(t)

    say("Варианты Пакета 5: %s → %s" % (a.src_bank, a.new_bank))
    say("допуски: ncc < %.2f; |Δimp| ≤ %.1f дБ; |Δrms| ≤ %.1f дБ; |ΔLUFS-M| ≤ %.2f дБ; |Δдлит| ≤ %.3f с"
        % (NCC_MAX, IMP_TOL_DB, RMS_TOL_DB, LUFS_TOL_DB, DUR_TOL_S))
    say("")
    say("%-40s %-34s | %6s %6s %6s %6s | %6s %6s %6s | %5s %5s %5s"
        % ("вариант", "исходник", "ΔLUFS", "Δimp", "Δrms", "Δпик", "Δдлит", "центр×", "Δsub", "ncc", "env", "spec"))
    worst = {"ncc": (0.0, ""), "imp": (0.0, ""), "rms": (0.0, ""), "lufs": (0.0, ""), "dur": (0.0, "")}
    for ev, src, new in variant_rows():
        ps, pn = os.path.join(a.src_bank, src), os.path.join(a.new_bank, new)
        if not os.path.isfile(pn):
            say("%-40s — файла варианта нет" % new)
            fails.append("%s: нет файла" % new)
            continue
        xs, sr = load(ps)
        xn, _ = load(pn)
        ms, mn = metrics(xs, sr), metrics(xn, sr)
        lu = S.loudness(xn.reshape(-1, 1), sr)["lufs_m_max"] - S.loudness(xs.reshape(-1, 1), sr)["lufs_m_max"]
        d_imp, d_rms = mn["imp"] - ms["imp"], mn["rms"] - ms["rms"]
        d_peak, d_dur = mn["peak"] - ms["peak"], mn["dur"] - ms["dur"]
        c, e, sp = pair(ps, pn)
        say("%-40s %-34s | %+6.2f %+6.2f %+6.2f %+6.2f | %+6.3f %6.2f %+5.1f | %5.2f %5.2f %5.1f"
            % (new, src, lu, d_imp, d_rms, d_peak, d_dur, mn["cent"] / ms["cent"], mn["sub"] - ms["sub"], c, e, sp))
        for key, val, lim in (("ncc", c, NCC_MAX), ("imp", abs(d_imp), IMP_TOL_DB), ("rms", abs(d_rms), RMS_TOL_DB),
                              ("lufs", abs(lu), LUFS_TOL_DB), ("dur", abs(d_dur), DUR_TOL_S)):
            if val > worst[key][0]:
                worst[key] = (val, new)
            if val > lim:
                fails.append("%s: %s %.2f > %.2f" % (new, key, val, lim))
        if mn["peak"] > -1.20:
            fails.append("%s: пик %.2f dBFS" % (new, mn["peak"]))
    say("")
    say("худшие: ncc %.2f (%s); |Δimp| %.2f дБ (%s); |Δrms| %.2f дБ (%s); |ΔLUFS| %.2f дБ (%s); |Δдлит| %.3f с (%s)"
        % (worst["ncc"][0], worst["ncc"][1], worst["imp"][0], worst["imp"][1], worst["rms"][0], worst["rms"][1],
           worst["lufs"][0], worst["lufs"][1], worst["dur"][0], worst["dur"][1]))

    # ── эталон: пары внутри событий, где варианты уже были ────────────────────
    sj = json.load(open(a.sounds_json, encoding="utf-8"))
    refs = []
    for ev, body in sj.items():
        names = sorted({(s if isinstance(s, str) else s["name"]).split(":", 1)[-1] + ".ogg" for s in body["sounds"]})
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                pa, pb = os.path.join(a.src_bank, names[i]), os.path.join(a.src_bank, names[j])
                if os.path.isfile(pa) and os.path.isfile(pb):
                    refs.append((ev, names[i], names[j]) + pair(pa, pb))
    if refs:
        say("")
        say("Эталон «разные дубли одного звука» — пары файлов внутри событий банка-источника: %d пар" % len(refs))
        for key, idx in (("ncc", 3), ("env", 4), ("spec", 5)):
            v = np.array([r[idx] for r in refs])
            say("  %-4s медиана %.2f, p90 %.2f, макс %.2f" % (key, float(np.median(v)), float(np.percentile(v, 90)), v.max()))
        top = sorted(refs, key=lambda r: -r[3])[:5]
        say("  самые похожие пары эталона: " + "; ".join("%s↔%s ncc %.2f" % (r[1], r[2], r[3]) for r in top))
    say("")
    say("ИТОГ: %s" % ("ВСЕ ВАРИАНТЫ ПРОШЛИ" if not fails else "ПРОВАЛОВ %d" % len(fails)))
    for x in fails:
        say("  x " + x)
    text = "\n".join(lines) + "\n"
    if a.report:
        with open(a.report, "w", encoding="utf-8") as fh:
            fh.write(text)
    print(text)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
