#!/usr/bin/env python3
"""Перерисовка тембра коротких звуков (one-shot): низкочастотная полка с нулевой фазой.

Зачем. Звук, у которого почти вся энергия лежит ниже 150 Гц, на ноутбуке и в
обычных наушниках пропадает: слышен только «хлюп» без тела. Этот инструмент
убирает часть низа и оставляет середину, не меняя длину файла и его пик.

Критерии (каждый можно отключить нулём):
  --dsmall  потеря на малом динамике (LUFS-M − LUFS-M после ФВЧ 150 Гц) ≤ значения, дБ;
  --low80   доля энергии ниже 80 Гц ≤ значения, %;
  --centre  спектральный центр ≥ значения, Гц.

Метод. d = y − s·LP(y), где LP — Баттерворт 4-го порядка с нулевой фазой (filtfilt).
Это ровно полка с нулевой фазой: ниже среза lp сигнал ослаблен на −20·lg(1−s) дБ,
выше — не тронут. Из сетки (lp, s) берётся пара с наименьшим вмешательством
(максимум оставшейся энергии низа), которая выполняет критерии с запасом.

Уровень. Пик возвращается к исходному (RMS при этом падает: крест-фактор растёт).
Громкость доводит калибровка (`volume` в sounds.json), поэтому RMS здесь не
восстанавливается и лимитер не нужен. Если исходный пик выше −1,2 dBFS, он
опускается до −1,2.

Длина файла не меняется: кодирование Vorbis без зазоров, число сэмплов проверяется.

CLI:
  python3 voice_redraw.py <вход.ogg> <выход.ogg> [--dsmall 2.8] [--low80 30] [--centre 0]
  python3 voice_redraw.py --measure <файл…>
  python3 voice_redraw.py --batch <список.json> <каталог-выход>   # список: [{in, out, dsmall, low80, centre}]
"""
import json
import os
import struct
import subprocess
import sys

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import soundlab as S  # noqa: E402

FF = os.environ.get("FFMPEG", "ffmpeg")
PEAK_CEIL_DB = -1.2
LPS = (80.0, 100.0, 120.0, 140.0, 160.0, 200.0, 240.0, 280.0)
SLOPES = (0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.85, 0.90)


def vorbis_bitrate(path):
    d = open(path, "rb").read()
    i = d.find(b"\x01vorbis")
    return struct.unpack("<i", d[i + 20:i + 24])[0] // 1000


def encode(y, out, br):
    p = subprocess.run([FF, "-v", "error", "-y", "-f", "f32le", "-ar", str(S.SR if hasattr(S, "SR") else 44100),
                        "-ac", "1", "-i", "-", "-c:a", "libvorbis", "-b:a", "%dk" % br, out],
                       input=y.astype(np.float32).tobytes(), capture_output=True)
    if p.returncode != 0:
        raise SystemExit(p.stderr.decode()[:400])


def metrics(x, sr):
    """x — [n, 1]. Возвращает метрики тембра и уровня."""
    full = S.loudness(x, sr)
    zk = S.k_weight(x, sr)
    ms = S.block_ms(zk, sr, pad=True)
    l = S._loud(ms)
    i = int(l.argmax())
    n = int(round(0.4 * sr))
    h = int(round(0.1 * sr))
    seg = x[i * h:i * h + n]
    if len(seg) < n:
        seg = np.vstack([seg, np.zeros((n - len(seg), x.shape[1]))])
    zs = S.k_weight(S.small_speaker(seg, sr), sr)
    l_s = S.OFFSET + 10.0 * np.log10(max(float((zs ** 2).sum(axis=1).mean()), 1e-30))
    x1 = x.mean(axis=1)
    nper = min(8192, max(256, len(x1)))
    f, p = signal.welch(x1, fs=sr, nperseg=nper, window="hann")
    tot = float(p.sum()) + 1e-30
    return {
        "lufs_m": full["lufs_m_max"], "l_small": l_s, "dsmall": full["lufs_m_max"] - l_s,
        "low80": 100.0 * float(p[f < 80.0].sum()) / tot,
        "below150": 100.0 * float(p[f < 150.0].sum()) / tot,
        "centre": float((f * p).sum()) / tot,
        "rms": S.db(float(np.sqrt((x1 ** 2).mean()))),
        "peak": S.db(float(np.abs(x).max())),
        "tp": S.true_peak(x),
        "dur": len(x) / sr,
    }


def shelf(x1, sr, lp, s):
    """Нулефазная низкочастотная полка: ниже lp −20·lg(1−s) дБ."""
    sos = signal.butter(4, lp, btype="low", fs=sr, output="sos")
    return x1 - s * signal.sosfiltfilt(sos, x1)


def low_energy(x1, sr, lp):
    sos = signal.butter(4, lp, btype="low", fs=sr, output="sos")
    return float((signal.sosfiltfilt(sos, x1) ** 2).mean())


def choose(x1, sr, dsmall, low80, centre, margin=0.2):
    """Наименьшее вмешательство, выполняющее критерии с запасом."""
    best = None
    for lp in LPS:
        for s in SLOPES:
            d = shelf(x1, sr, lp, s)
            m = metrics(d.reshape(-1, 1), sr)
            ok = True
            if dsmall and m["dsmall"] > dsmall - margin:
                ok = False
            if low80 and m["low80"] > low80 - 1.0:
                ok = False
            if centre and m["centre"] < centre * 1.05:
                ok = False
            if not ok:
                continue
            kept = (1.0 - s) ** 2 * low_energy(x1, sr, lp)   # сколько энергии низа осталось
            if best is None or kept > best[0]:
                best = (kept, lp, s, m)
    return best


def redraw(in_path, out_path, dsmall=2.8, low80=30.0, centre=0.0, verbose=True):
    x, sr, _ = S.decode(in_path)
    x1 = x.mean(axis=1)
    m0 = metrics(x, sr)
    best = choose(x1, sr, dsmall, low80, centre)
    if best is None:
        raise SystemExit("параметры не подобрались: %s" % in_path)
    _, lp, s, _ = best
    d = shelf(x1, sr, lp, s)
    p0 = min(m0["peak"], PEAK_CEIL_DB)
    d *= 10.0 ** (p0 / 20.0) / float(np.abs(d).max())
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    encode(d, out_path, vorbis_bitrate(in_path))
    z, sr2, _ = S.decode(out_path)
    # ffmpeg не обрезает хвост по грануле так же, как это делает игра (stb_vorbis),
    # поэтому длины совпадают с точностью до одного блока (≤ 128 сэмплов = 2,9 мс).
    if abs(len(z) - len(x)) > 512 or sr2 != sr:
        raise SystemExit("длина изменилась: %d → %d сэмплов (%s)" % (len(x), len(z), out_path))
    m1 = metrics(z, sr)
    if verbose:
        print("%-38s lp %3.0f Гц s %.2f | Δsmall %4.1f→%4.1f | <80 %5.1f→%5.1f%% | центр %4.0f→%4.0f | "
              "RMS %6.1f→%6.1f | пик %5.1f→%5.1f | TP %+5.1f→%+5.1f | %.3f с" % (
                  os.path.basename(in_path), lp, s, m0["dsmall"], m1["dsmall"], m0["low80"], m1["low80"],
                  m0["centre"], m1["centre"], m0["rms"], m1["rms"], m0["peak"], m1["peak"], m0["tp"], m1["tp"], m1["dur"]))
    return {"file": os.path.basename(in_path), "lp": lp, "slope": s, "before": m0, "after": m1}


def main(argv):
    a = argv[1:]
    if a and a[0] == "--measure":
        for p in a[1:]:
            x, sr, _ = S.decode(p)
            m = metrics(x, sr)
            print("%-40s Δsmall %4.1f | <80 %5.1f%% | <150 %5.1f%% | центр %5.0f Гц | RMS %6.1f | пик %5.1f | TP %+5.1f | %.3f с" % (
                os.path.basename(p), m["dsmall"], m["low80"], m["below150"], m["centre"], m["rms"], m["peak"], m["tp"], m["dur"]))
        return 0
    if a and a[0] == "--batch":
        jobs = json.load(open(a[1], encoding="utf-8"))
        outdir = a[2]
        res = []
        for j in jobs:
            res.append(redraw(j["in"], os.path.join(outdir, j["out"]), j.get("dsmall", 2.8), j.get("low80", 30.0), j.get("centre", 0.0)))
        json.dump(res, open(os.path.join(outdir, "_redraw_report.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return 0
    if len(a) < 2:
        print(__doc__)
        return 1
    opt = {"--dsmall": 2.8, "--low80": 30.0, "--centre": 0.0}
    args = []
    i = 0
    while i < len(a):
        if a[i] in opt:
            opt[a[i]] = float(a[i + 1])
            i += 2
        else:
            args.append(a[i])
            i += 1
    redraw(args[0], args[1], opt["--dsmall"], opt["--low80"], opt["--centre"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
